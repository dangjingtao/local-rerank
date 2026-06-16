@echo off
echo ==========================================
echo     正在启动本地 Rerank 服务...
echo     模型将保存在 D:\local_rerank\hf_cache
echo ==========================================
call venv\Scripts\activate
pip install transformers==4.37.0 -i https://pypi.tuna.tsinghua.edu.cn/simple
python rerank_server.py
pause