# local_rerank

本项目提供一个本地部署的 ReRank 服务，使用 `BAAI/bge-reranker-v2-m3` 模型，对召回结果做相关性重排。

服务基于 FastAPI，接口风格尽量兼容 OpenAI 兼容服务商和常见通用 Rerank 服务。

## 功能概览

- 提供 `POST /v1/rerank` 重排接口
- 提供 `GET /v1/models` 模型列表接口
- 提供 `GET /health` 健康检查接口
- 支持 `query + documents` 基础调用
- 支持 `model`、`top_n`、`top_k`、`return_documents`、`max_length`
- 支持文档数组元素为字符串，或带 `text` / `content` 字段的对象

## 运行环境

- Python 虚拟环境：`venv`
- 默认端口：`9997`
- 默认模型：`BAAI/bge-reranker-v2-m3`

## 启动服务

```powershell
venv\Scripts\python.exe rerank_server.py
```

启动后默认监听：

```text
http://0.0.0.0:9997
```

本机访问地址通常为：

```text
http://localhost:9997
```

## 接口说明

### 1. POST /v1/rerank

对候选文档做相关性打分和排序。

#### 请求体

```json
{
  "model": "BAAI/bge-reranker-v2-m3",
  "query": "人工智能",
  "documents": [
    "机器学习入门",
    "深度学习技术",
    "自然语言处理"
  ],
  "top_n": 2,
  "return_documents": false,
  "max_length": 512
}
```

#### 请求字段

- `model`
  - 可选
  - 当前仅支持 `BAAI/bge-reranker-v2-m3`
- `query`
  - 必填
  - 查询文本
- `documents`
  - 必填
  - 待重排文档列表
  - 支持两种形式：
    - `string[]`
    - `{"text": "..."}[]` 或 `{"content": "..."}[]`
- `top_n`
  - 可选
  - 返回前 N 条结果
- `top_k`
  - 可选
  - 与 `top_n` 等价；若同时存在，优先使用 `top_n`
- `return_documents`
  - 可选
  - 为 `true` 时，在返回结果中附带原始文档文本
- `max_length`
  - 可选
  - 编码时的最大截断长度，默认 `512`

#### 返回体

```json
{
  "id": "rerank-1781356978230",
  "object": "list",
  "model": "BAAI/bge-reranker-v2-m3",
  "results": [
    {
      "index": 0,
      "relevance_score": 1.013671875,
      "document": null
    },
    {
      "index": 1,
      "relevance_score": 0.388427734375,
      "document": null
    }
  ],
  "meta": {
    "model": "BAAI/bge-reranker-v2-m3",
    "input_count": 2,
    "returned_count": 2,
    "max_length": 512
  }
}
```

#### 返回字段说明

- `results[].index`
  - 原始文档在输入数组中的下标
- `results[].relevance_score`
  - 模型打分，数值越高表示相关性越强
- `results[].document`
  - 仅当 `return_documents=true` 时返回原始文档文本

#### 错误返回示例

```json
{
  "detail": {
    "error": {
      "message": "Unsupported model 'bad-model'. Available model: 'BAAI/bge-reranker-v2-m3'.",
      "type": "invalid_request_error",
      "param": "model",
      "code": "model_not_found"
    }
  }
}
```

### 2. GET /v1/models

返回当前服务可用模型列表。

#### 示例响应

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

返回服务状态、设备信息和当前模型信息。

#### 示例响应

```json
{
  "ok": true,
  "device": "cuda",
  "model": "BAAI/bge-reranker-v2-m3",
  "gpu": "NVIDIA ..."
}
```

## 与评测软件配置项的对应关系

如果外部评测软件通过“OpenAI 兼容服务商”方式接入本项目，建议按下面方式配置。

### 建议保留的界面字段

- `当前平台`
  - 保留
  - 选择 `OpenAI兼容服务商`
- `当前模型`
  - 保留
  - 填写 `BAAI/bge-reranker-v2-m3`
- `Top N`
  - 保留
  - 映射到请求体中的 `top_n`

### 可选保留的界面字段

- `Score Threshold`
  - 可保留
  - 不传给本项目接口
  - 建议由评测软件在收到 `results` 后，按 `relevance_score` 做本地过滤

### 建议隐藏或固定的字段

- `Window Size`
  - 建议隐藏
  - 当前接口不支持该参数
- `Strategy`
  - 建议固定为 `Cross-Encoder`
  - 当前模型本质上就是 Cross-Encoder，不支持切换其他策略

## 评测软件字段映射

建议映射关系如下：

- `当前平台`
  - 不进入请求体
  - 仅用于指定请求地址
- `当前模型`
  - 映射为 `model`
- `Top N`
  - 映射为 `top_n`
- `Score Threshold`
  - 不映射到接口
  - 由评测软件自己按返回分数过滤
- `Window Size`
  - 不映射
- `Strategy`
  - 不映射

## 推荐请求示例

### 最小可用请求

```json
{
  "model": "BAAI/bge-reranker-v2-m3",
  "query": "用户问题",
  "documents": [
    "候选文档1",
    "候选文档2",
    "候选文档3"
  ],
  "top_n": 5
}
```

### 文档对象请求

```json
{
  "model": "BAAI/bge-reranker-v2-m3",
  "query": "用户问题",
  "documents": [
    {
      "text": "候选文档1"
    },
    {
      "content": "候选文档2"
    }
  ],
  "top_n": 5,
  "return_documents": true
}
```

## curl 调用示例

### 调用 /v1/rerank

```bash
curl -X POST "http://localhost:9997/v1/rerank" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"BAAI/bge-reranker-v2-m3\",\"query\":\"人工智能\",\"documents\":[\"机器学习入门\",\"深度学习技术\",\"自然语言处理\"],\"top_n\":2}"
```

### 调用 /v1/models

```bash
curl "http://localhost:9997/v1/models"
```

### 调用 /health

```bash
curl "http://localhost:9997/health"
```

## 注意事项

- 当前服务只支持一个本地模型：`BAAI/bge-reranker-v2-m3`
- 若传入其他 `model`，接口会返回 `400`
- `Score Threshold` 不是服务端参数，应由调用方自行处理
- `Window Size` 当前无实际作用，不建议暴露
- 首次启动时模型可能需要下载，文件会缓存到项目目录下的 `hf_cache`

## 当前适配建议

如果你的外部系统是“RAG 评测工具”或“OpenAI 兼容接入面板”，推荐最少只保留以下配置项：

- `当前平台`
- `当前模型`
- `Top N`

如果希望保留评测过滤能力，可额外保留：

- `Score Threshold`
