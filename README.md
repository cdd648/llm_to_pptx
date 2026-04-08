# llm_to_pptx

Repository name: `llm_to_pptx`

把信息图图片转成高还原、可编辑的 PPTX。

项目会先用多模态模型识别图片里的文本位置和样式，再生成一张去掉文字的干净背景图，最后把可编辑文本重新铺回 PPT。

## 现在支持的后端

- Google Gemini 原生接口
- OpenAI 兼容代理
- ModelScope OpenAI 兼容文本分析 + ModelScope 异步图片编辑

## 安装

```bash
pip install -r requirements.txt
```

## 配置

复制 `.env.example` 为 `.env`，然后填写你的密钥。

### 1. Google Gemini

```bash
GEMINI_API_KEY=your_google_api_key
GEMINI_BASE_URL=
```

### 2. ModelScope

```bash
GEMINI_API_KEY=your_modelscope_token
GEMINI_BASE_URL=https://api-inference.modelscope.cn/v1
TEXT_ANALYSIS_MODEL_DEFAULT=moonshotai/Kimi-K2.5
IMAGE_EDIT_MODEL_DEFAULT=FireRedTeam/FireRed-Image-Edit-1.1
```

说明：

- `GEMINI_API_KEY` 这个变量名为了兼容旧代码保留不变，也可以直接填 ModelScope Token。
- ModelScope 文本分析走 `chat.completions`。
- ModelScope 图片编辑走 `v1/images/generations` 异步任务轮询。

## CLI 用法

```bash
# 单张图片
python generate_pptx.py --image path/to/image.png --output output.pptx

# 批量处理目录
python generate_pptx.py --image-dir examples/demo --output output.pptx

# 保留擦字后的干净背景图
python generate_pptx.py --image-dir examples/demo --output output.pptx --keep-clean

# 指定 ModelScope 模型
python generate_pptx.py ^
  --image path/to/image.png ^
  --output output.pptx ^
  --model moonshotai/Kimi-K2.5 ^
  --image-edit-model FireRedTeam/FireRed-Image-Edit-1.1
```

## Web UI

```bash
streamlit run app.py
```

在侧边栏里：

- `API Key / Token` 填 Google Key、代理 Key 或 ModelScope Token
- `API Base URL` 填代理地址；如果是 ModelScope，填 `https://api-inference.modelscope.cn/v1`
- 文本分析模型可填 `moonshotai/Kimi-K2.5`
- 图片编辑模型可填 `FireRedTeam/FireRed-Image-Edit-1.1`

## 说明

- ModelScope 图片编辑接口是异步任务，首次返回 `task_id` 后项目会自动轮询直到成功或失败。
- 不同 OpenAI 兼容代理对图片编辑的支持差异很大；如果失败，可以先勾选“直接使用原图生成 PPTX”兜底。
