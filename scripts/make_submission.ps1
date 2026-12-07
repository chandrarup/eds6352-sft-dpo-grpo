# Build submission/Team11_Code.zip: code only (no data, models, checkpoints or results).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$stage = Join-Path $env:TEMP "team11_code_stage"
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
$pkg = Join-Path $stage "Team11_Code"
New-Item -ItemType Directory -Force $pkg | Out-Null
$items = @("Team11_SFT_DPO_GRPO.ipynb", "README.md", "requirements_core.txt", "requirements.txt", "src", "scripts", "cloud")
foreach ($i in $items) { Copy-Item -Recurse $i $pkg }
Get-ChildItem $pkg -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
Remove-Item "$pkg\scripts\make_submission.ps1"
# code that only draws report figures or tables (not needed to reproduce the results)
Remove-Item "$pkg\src\make_figures.py", "$pkg\src\analyze.py", "$pkg\src\compare.py"
# refuse to package anything that looks like a secret
$hits = Get-ChildItem $pkg -Recurse -File | Select-String -Pattern 'sk-ant-[A-Za-z0-9]', 'hf_[A-Za-z0-9]{30,}', 'ak-[A-Za-z0-9]{20,}', 'as-[A-Za-z0-9]{20,}'
if ($hits) { $hits | ForEach-Object { "SECRET? $($_.Path):$($_.LineNumber)" }; throw "possible secret found; nothing packaged" }
New-Item -ItemType Directory -Force submission | Out-Null
$zip = Join-Path $root "submission\Team11_Code.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path $pkg -DestinationPath $zip
$n = (Get-ChildItem $pkg -Recurse -File).Count
"packaged $n files -> $zip ($([math]::Round((Get-Item $zip).Length / 1KB)) KB)"
