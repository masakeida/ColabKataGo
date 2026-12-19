# ==============================================================================
# 0. 設定 (Windows で取得した PUBLIC KEY を貼り付けてください)
# ==============================================================================
# ★C:\Users\densuke\.ssh\colab_key.pub の中身（ssh-rsa AAA...）
PUBLIC_KEY = """ssh-rsa AAA..."""


# ==============================================================================
# 1. SSH サービスの設定
# ==============================================================================
print("1/5: SSH サービスを設定中...")

import os, subprocess, time, re, urllib.request, zipfile

os.makedirs("/var/run/sshd", exist_ok=True)
os.makedirs("/root/.ssh", exist_ok=True)

with open('/root/.ssh/authorized_keys', 'w') as f:
    f.write(PUBLIC_KEY.strip() + "\n")
os.chmod('/root/.ssh/authorized_keys', 0o600)

sshd_config = """
Port 22
ListenAddress 0.0.0.0
PermitRootLogin yes
PubkeyAuthentication yes
AuthorizedKeysFile .ssh/authorized_keys
PasswordAuthentication no
StrictModes no
"""
with open('/etc/ssh/sshd_config', 'w') as f:
    f.write(sshd_config)

subprocess.run("pkill -9 sshd", shell=True)
subprocess.run("nohup /usr/sbin/sshd -D > /dev/null 2>&1 &", shell=True)
time.sleep(2)


# ==============================================================================
# 2. KataGo v1.19.0 (CUDA 13.2 / cuDNN 9.24.0 版) の配置
# ==============================================================================
print("2/5: CUDA版 KataGo バイナリと依存ライブラリを配置中...")

# 基本的な依存ライブラリ
subprocess.run(
    "apt-get update -qq && "
    "apt-get install -y -qq libzip-dev libgoogle-perftools4 wget unzip "
    "> /dev/null 2>&1",
    shell=True
)

subprocess.run(
    "ln -sf /usr/lib/x86_64-linux-gnu/libzip.so.4 "
    "/usr/lib/x86_64-linux-gnu/libzip.so.5 2>/dev/null || true",
    shell=True
)

# KataGo 1.19.0 CUDA 13.2 + cuDNN 9.24.0
subprocess.run(
    "rm -rf /content/katago.zip /content/katago_bin /usr/local/bin/katago",
    shell=True
)

url = "https://github.com/lightvector/KataGo/releases/download/v1.19.0/katago-v1.19.0-cuda13.2-cudnn9.24.0-linux-x64.zip"

req = urllib.request.Request(
    url,
    headers={'User-Agent': 'Mozilla/5.0'}
)

with urllib.request.urlopen(req) as response, open('/content/katago.zip', 'wb') as out_file:
    out_file.write(response.read())

with zipfile.ZipFile('/content/katago.zip', 'r') as zip_ref:
    zip_ref.extractall('/content/katago_bin')

katago_binary = None

for root, dirs, files in os.walk('/content/katago_bin'):
    if "katago" in files:
        katago_binary = os.path.join(root, "katago")
        break

if katago_binary:
    subprocess.run(
        f"cp {katago_binary} /usr/local/bin/katago",
        shell=True
    )
    subprocess.run(
        "chmod +x /usr/local/bin/katago",
        shell=True
    )
else:
    raise RuntimeError("KataGo バイナリの抽出に失敗しました。")

# 起動用ラッパースクリプト
from pathlib import Path

nvidia_root = Path("/usr/local/lib/python3.13/dist-packages/nvidia")

lib_dirs = sorted(
    str(p) for p in nvidia_root.glob("*/lib") if p.is_dir()
)

base_dirs = [
    "/usr/lib64-nvidia",
    "/usr/lib/x86_64-linux-gnu",
    "/usr/local/cuda/lib64",
]

library_path = ":".join(base_dirs + lib_dirs)

wrapper_script = f"""#!/bin/bash
export LD_LIBRARY_PATH="{library_path}:$LD_LIBRARY_PATH"
exec /usr/local/bin/katago "$@"
"""

with open("/usr/local/bin/run_katago.sh", "w") as f:
    f.write(wrapper_script)

subprocess.run(
    "chmod +x /usr/local/bin/run_katago.sh",
    shell=True
)

# ==============================================================================
# 3. CUDA 用設定ファイル (katago.cfg) とモデルの準備
# ==============================================================================
print("3/5: katago.cfg (CUDA用) と思考モデルの準備中...")

katago_cfg_content = """# simple gtp_human1d_example.cfg
logDir = gtp_logs
logAllGTPCommunication = true
logSearchInfo = true
logSearchInfoForChosenMove = false
logToStderr = false
rules = japanese
allowResignation = true
resignThreshold = -0.99
resignConsecTurns = 20
resignMinScoreDifference = 40
resignMinMovesPerBoardArea = 0.4
maxVisits = 40
numSearchThreads = 1
lagBuffer = 1.0
delayMoveScale = 2.0
delayMoveMax = 10.0
humanSLProfile = preaz_1d
humanSLChosenMoveProp = 1.0
humanSLChosenMoveIgnorePass = true
humanSLChosenMovePiklLambda = 100000000
humanSLRootExploreProbWeightless = 0.0
humanSLRootExploreProbWeightful = 0.0
humanSLPlaExploreProbWeightless = 0.0
humanSLPlaExploreProbWeightful = 0.0
humanSLOppExploreProbWeightless = 0.0
humanSLOppExploreProbWeightful = 0.0
humanSLCpuctExploration = 0.50
humanSLCpuctPermanent = 0.2
chosenMoveTemperatureEarly = 0.85
chosenMoveTemperature = 0.70
chosenMoveTemperatureHalflife = 80
chosenMoveTemperatureOnlyBelowProb = 0.01  # temperature only starts to dampen moves below this
chosenMoveSubtract = 0
chosenMovePrune = 0
nnCacheSizePowerOfTwo = 17
nnMutexPoolSizePowerOfTwo = 14
ignorePreRootHistory = false
analysisIgnorePreRootHistory = false
rootNumSymmetriesToSample = 2
useLcbForSelection = false
winLossUtilityFactor = 1.0
staticScoreUtilityFactor = 0.30
dynamicScoreUtilityFactor = 0.00
useUncertainty = false
subtreeValueBiasFactor = 0.0
useNoisePruning = false
"""

with open('/content/katago_human5k.cfg', 'w') as f:
    f.write(katago_cfg_content)

if not os.path.exists("/content/kata1.bin.gz"):
    model_url = "https://media.katagotraining.org/uploaded/networks/models/kata1/kata1-tf3-b11c768-s12382M-d6533M.bin.gz"

    req = urllib.request.Request(
        model_url,
        headers={'User-Agent': 'katago-colab/1.0'}
    )

    with urllib.request.urlopen(req) as response, open('/content/kata1.bin.gz', 'wb') as out_file:
        out_file.write(response.read())

# Human SL model
human_model_path = "/content/b18c384nbt-humanv0.bin.gz"
human_model_url = "https://github.com/lightvector/KataGo/releases/download/v1.15.0/b18c384nbt-humanv0.bin.gz"

if not os.path.exists(human_model_path):
    print("Human SL model をダウンロード中...")
    urllib.request.urlretrieve(human_model_url, human_model_path)
else:
    print("Human SL model は既に存在します。")

# ==============================================================================
# 4. Cloudflare Tunnel の起動
# ==============================================================================
print("4/5: Cloudflare Tunnel を起動中 (URL 発行待ち)...")

subprocess.run("pkill -9 cloudflared", shell=True)

if not os.path.exists("/usr/local/bin/cloudflared"):
    subprocess.run("wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared", shell=True)
    subprocess.run("chmod +x /usr/local/bin/cloudflared", shell=True)

with open('/content/cloudflared.log', 'w') as log_file:
    subprocess.Popen(["cloudflared", "tunnel", "--url", "tcp://localhost:22"], stdout=log_file, stderr=log_file)

# URL 発行を最大15秒待機
host_domain = None
for _ in range(15):
    time.sleep(1)
    if os.path.exists('/content/cloudflared.log'):
        with open('/content/cloudflared.log', 'r') as f:
            log_content = f.read()
            match = re.search(r'https://([a-zA-Z0-9-]+\.trycloudflare\.com)', log_content)
            if match:
                host_domain = match.group(1)
                break


# ==============================================================================
# 5. 実行結果の表示
# ==============================================================================
print("5/5: 準備完了！")

if host_domain:
    print("\n==========================================")
    print("【1】PowerShell での動作テスト用コマンド:")
    print(f'ssh -i C:\\Users\\densuke\\.ssh\\colab_key -o StrictHostKeyChecking=no -o ProxyCommand="cloudflared access tcp --hostname %h" root@{host_domain} /usr/local/bin/run_katago.sh gtp -config /content/katago_human5k.cfg -model /content/kata1.bin.gz -human-model /content/b18c384nbt-humanv0.bin.gz')
    print("\n【2】Sabaki に登録する Command Arguments:")
    print(f'-i C:\\Users\\densuke\\.ssh\\colab_key -o StrictHostKeyChecking=no -o ProxyCommand="cloudflared access tcp --hostname %h" root@{host_domain} /usr/local/bin/run_katago.sh gtp -config /content/katago_human5k.cfg -model /content/kata1.bin.gz -human-model /content/b18c384nbt-humanv0.bin.gz')
    print("==========================================")
else:
    print("\nCloudflare の URL 取得に失敗しました。ログを確認してください:")
    if os.path.exists('/content/cloudflared.log'):
        with open('/content/cloudflared.log', 'r') as f:
            print(f.read())
