# 大六壬 (Da Liu Ren) 占课排盘工具

纯 Python 实现的大六壬术数排盘计算工具，零外部依赖（Web 界面除外）。

## 安装

```bash
cd daliuren
pip install -e .
```

## 命令行使用

```bash
# 文本输出
python -m daliuren.cli -d 2024-03-15 -t 09:30

# JSON 输出
python -m daliuren.cli -d 2024-03-15 -t 09:30 --output json
```

## Python API

```python
from daliuren import calculate_chart
from datetime import datetime

chart = calculate_chart(datetime(2024, 3, 15, 9, 30))
print(chart.three_transmissions.school_name)  # 重审
print(chart.four_lessons)
```

## Web 界面

### 本地运行

```bash
pip install gradio
python web.py
# 打开 http://127.0.0.1:7860
```

### 生成公开分享链接

```bash
python web.py --share
# 会生成一个 72 小时有效的公开链接，发送给他人即可使用
```

### 部署到 Hugging Face Spaces (免费永久链接)

1. 在 [huggingface.co/spaces](https://huggingface.co/spaces) 创建新 Space (SDK: Gradio)
2. 将本目录推送到 Space 仓库
3. Hugging Face 会自动部署，生成 `https://你的用户名-空间名.hf.space` 链接

## 功能

- 节气精确计算（Meeus 天文算法，1900–2100 年）
- 四柱排盘（年柱/月柱/日柱/时柱）
- 天盘/地盘
- 四课推导
- 三传（九宗门完整实现）
- 贵人十二天将分布
- 遁干 + 空亡
- 六亲
- 46 神煞

## 许可

MIT License
