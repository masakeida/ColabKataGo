# ColabKataGo
KataGo on Google Colab

Google Colab で KataGo を動かして、Sabaki 等で接続するための python スクリプトです。

## ローカルの Windows 環境での準備

ユーザーの環境を以下の通りとしています。自分の環境に合わせて変更してください。
```
C:\Users\densuke
```

SSH の公開鍵と秘密鍵のペアを使ってログインするために、鍵を生成します。PowerShellで以下のコマンドを実行してください。必要に応じて ```$HOME\.ssh```を作成してください。
```
ssh-keygen -t rsa -b 2048 -f $HOME\.ssh\colab_key -N '""'
```

Cloudflare SSH トンネルを経由するために、Windows の PowerShell で cloudflared コマンドをインストールします。
```
winget install --id Cloudflare.cloudflared
```

## Google Colab でスクリプトを実行。

ランタイムとしてT4などのGPUを選択してください。セルにスクリプトを入れて実行してください。ColabKataGo.py は KataGo そのまま、ColabKataGoHuman1d.py は人間モデルを用いて初段レベルに調整されたものです。スクリプトの ```humanSLProfile = preaz_1d``` を書き換えることで、20k から 9d を選択できます。

スクリプトを実行して、正常に設定されると、
```
==========================================
【1】PowerShell での動作テスト用コマンド:
ssh -i C:\Users\densuke\.ssh\colab_key -o StrictHostKeyChecking=no -o ProxyCommand="cloudflared access tcp --hostname %h" root@*****.trycloudflare.com /usr/local/bin/run_katago.sh gtp -config /content/katago.cfg -model /content/kata1.bin.gz

【2】Sabaki に登録する Command Arguments:
-i C:\Users\densuke\.ssh\colab_key -o StrictHostKeyChecking=no -o ProxyCommand="cloudflared access tcp --hostname %h" root@*****.trycloudflare.com /usr/local/bin/run_katago.sh gtp -config /content/katago.cfg -model /content/kata1.bin.gz
==========================================
```
と表示されます。

Sabaki を起動して「エンジンを管理...」を選び、エンジン名を例えば ```ColabKataGo``` として、path を ```ssh```、Optional arguments に【2】に表示されている ```-i C:\Users\densuke\.ssh\colab_key -o StrictHostKeyChecking=no -o ProxyCommand="cloudflared access tcp --hostname %h" root@*****.trycloudflare.com /usr/local/bin/run_katago.sh gtp -config /content/katago.cfg -model /content/kata1.bin.gz``` を入れて、接続してください。Cloudflare のアドレスは毎回変わるので、表示されたものをコピーしてください。
