# Agent 经验总结

## 项目概述
本项目是一个基于 FastAPI 的本地重排序服务，使用 BAAI/bge-reranker-v2-m3 模型提供文档相关性评分功能。

## 实现的接口

### 1. POST /rerank
文档重排序接口，接收查询语句和文档列表，返回按相关性排序的结果。

**请求参数：**
- `query`: 查询字符串
- `documents`: 文档数组（支持字符串或包含 `content`/`text` 字段的对象）

**返回结构：**
```json
{
  "id": "local-rerank",
  "results": [{"index": 0, "relevance_score": 5.23}, ...],
  "meta": {"model": "BAAI/bge-reranker-v2-m3"}
}
```

### 2. GET /models (新增)
OpenAI API 兼容的模型列表接口。

**返回结构：**
```json
{
  "object": "list",
  "data": [
    {
      "id": "BAAI/bge-reranker-v2-m3",
      "object": "model",
      "created": 1715367049,
      "owned_by": "BAAI"
    }
  ]
}
```

### 3. GET /health
健康检查接口，返回服务状态信息。

**返回结构：**
```json
{
  "ok": true,
  "device": "cuda" | "cpu",
  "model": "BAAI/bge-reranker-v2-m3",
  "gpu": "GPU名称" | null
}
```

## 技术经验

### 1. OpenAI API 兼容规范
- `/models` 接口返回格式必须包含 `object: "list"` 和 `data` 数组
- 每个模型对象包含 `id`、`object`、`created`、`owned_by` 字段
- `created` 为 Unix 时间戳格式

### 2. Windows 环境编码问题
- Windows 控制台默认使用 GBK 编码
- 代码中使用 emoji 字符可能导致 `UnicodeEncodeError`
- **解决方案**：移除 print 语句中的 emoji 字符，使用纯文本输出

### 3. 进程管理
- 端口占用时会报 `Errno 10048` 错误
- 使用 `tasklist | findstr python` 查看 Python 进程
- 使用 `taskkill /F /PID <进程ID>` 强制终止进程

### 4. 虚拟环境使用
- 使用项目虚拟环境可避免全局环境依赖冲突
- 启动命令：`venv\Scripts\python.exe rerank_server.py`

### 5. 模型加载注意事项
- 首次启动会下载模型文件，需确保网络畅通
- 模型会缓存到 `hf_cache` 目录
- 支持 CUDA 和 CPU 自动检测

## 服务配置
- 端口：9997
- 模型：BAAI/bge-reranker-v2-m3
- 支持 CORS 跨域访问

## 使用示例

```bash
# 启动服务
venv\Scripts\python.exe rerank_server.py

# 测试 /models 接口
curl http://localhost:9997/models

# 测试 /rerank 接口
curl -X POST http://localhost:9997/rerank \
  -H "Content-Type: application/json" \
  -d '{"query": "人工智能", "documents": ["机器学习入门", "深度学习技术", "自然语言处理"]}'

# 测试 /health 接口
curl http://localhost:9997/health
```
