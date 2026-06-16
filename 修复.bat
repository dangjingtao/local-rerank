@echo off
chcp 65001
title 🚀 环境终极修复工具
echo ==========================================
echo  1. 正在彻底删除旧环境...
rd /s /q venv
echo  2. 正在重新创建虚拟环境...
python -m venv venv
call venv\Scripts\activate.bat
echo  3. 正在安装兼容的 PyTorch (CUDA 11.8 稳定版)...
pip install torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 --index-url https://download.pytorch.org/whl/cu118
echo  4. 正在安装最新版 Transformers...
pip install -U transformers
echo  5. 正在安装其他依赖...
pip install fastapi uvicorn[socket] pydantic numpy
echo.
echo ==========================================
echo  🎉 修复完成！请按任意键测试运行！
echo ==========================================
pause