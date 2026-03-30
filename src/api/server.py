"""
FastAPI 服务 - 提供数据查询 API
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Optional, Dict
from pathlib import Path
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.storage.database import Database


def create_app(db_path: str = "signals.db"):
    """创建 FastAPI 应用"""
    app = FastAPI(
        title="Demand Monitor API",
        description="需求监控系统 API",
        version="1.0.0"
    )
    
    # CORS 配置
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 初始化数据库
    db = Database(db_path)
    
    # 模板配置
    templates_dir = project_root / "templates"
    templates = Jinja2Templates(directory=str(templates_dir))
    
    @app.get("/", response_class=HTMLResponse)
    async def root():
        """Dashboard 首页"""
        try:
            template_file = templates_dir / "index.html"
            if template_file.exists():
                with open(template_file, 'r', encoding='utf-8') as f:
                    html = f.read()
                return HTMLResponse(content=html)
            else:
                return HTMLResponse(content="<h1>Demand Monitor API</h1><p>API is running. Visit /docs for documentation.</p>")
        except Exception as e:
            return HTMLResponse(content=f"<h1>Demand Monitor API</h1><p>API is running. Visit /docs for documentation.</p><p>Error loading template: {e}</p>")
    
    @app.get("/api/signals")
    async def get_signals(
        days: int = Query(7, description="查询天数"),
        limit: int = Query(100, description="返回数量"),
        category: Optional[str] = Query(None, description="分类过滤"),
        min_score: float = Query(0, description="最低分数")
    ):
        """获取信号列表"""
        try:
            if category:
                signals = db.get_signals_by_category(category, limit)
            else:
                signals = db.get_recent_signals(days, limit)
            
            # 过滤分数
            signals = [s for s in signals if s.get('signal_score', 0) >= min_score]
            
            # 解析 keywords 字段
            import json
            for signal in signals:
                if signal.get('keywords'):
                    signal['keywords'] = json.loads(signal['keywords'])
            
            return {"signals": signals, "count": len(signals)}
        
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/signals/{signal_id}")
    async def get_signal(signal_id: int):
        """获取单个信号详情"""
        try:
            signals = db.get_recent_signals(days=365, limit=10000)
            for signal in signals:
                if signal['id'] == signal_id:
                    import json
                    if signal.get('keywords'):
                        signal['keywords'] = json.loads(signal['keywords'])
                    return signal
            
            raise HTTPException(status_code=404, detail="Signal not found")
        
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/statistics")
    async def get_statistics(days: int = Query(7, description="统计天数")):
        """获取统计数据"""
        try:
            stats = db.get_statistics(days)
            return stats
        
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/categories")
    async def get_categories():
        """获取分类列表"""
        try:
            stats = db.get_statistics(days=30)
            categories = stats.get('by_category', {})
            return [{"name": k, "count": v} for k, v in sorted(categories.items(), key=lambda x: x[1], reverse=True)]
        
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/export")
    async def export_data(
        format: str = Query("json", description="导出格式"),
        days: int = Query(30, description="导出天数")
    ):
        """导出数据"""
        try:
            if format == "json":
                data = db.export_to_json(days)
                return JSONResponse(content=data)
            else:
                raise HTTPException(status_code=400, detail="Unsupported format")
        
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @app.get("/api/health")
    async def health_check():
        """健康检查"""
        return {"status": "healthy", "timestamp": "2026-03-31T00:00:00Z"}
    
    return app


def run_server(host: str = "127.0.0.1", port: int = 8000, db_path: str = "signals.db"):
    """运行服务器"""
    import uvicorn
    
    app = create_app(db_path)
    
    print(f"\n🚀 Demand Monitor API Server")
    print(f"📍 Running on http://{host}:{port}")
    print(f"📚 API Docs: http://{host}:{port}/docs")
    print(f"\nPress Ctrl+C to stop\n")
    
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
