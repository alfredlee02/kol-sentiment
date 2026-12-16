# 豬髀 KOL 情緒 v0.1

個人用 PWA：KOL 帖文語氣比例（唔係倉位／買賣建議）。

## 本機打開

```bash
cd /workspace/kol-sentiment
python3 - <<'PY'
import http.server, socketserver, os
os.chdir('/workspace/kol-sentiment')
print('http://127.0.0.1:8899/', flush=True)
with socketserver.TCPServer(('127.0.0.1', 8899), http.server.SimpleHTTPRequestHandler) as httpd:
    httpd.serve_forever()
PY
```

瀏覽器開 `http://127.0.0.1:8899/`（唔好用 8765，嗰度可能係行情板）。

## 重建快照

有 `data/posts-raw.json` 之後：

```bash
python3 scripts/build-snapshot.py
```

## 注意

- 讀唔到 `data/latest.json` 會顯示載入失敗，唔會靜靜用舊資料。
- Service worker cache：`kol-sentiment-v0.1.0`；`latest.json` 永遠 network-first。
- 未推 GitHub、未公開上線。
