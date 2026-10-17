# Full pipeline: baseline eval -> SFT -> DPO (data + train) -> GRPO -> eval each -> comparison.
# Skips any stage whose output already exists, so it can be re-run after an interruption.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:HF_HOME = "$PSScriptRoot\.hf_cache"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
$env:PYTHONWARNINGS = "ignore"
$py = "$PSScriptRoot\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force logs | Out-Null

function Stage($name, $done, [string[]]$cmd) {
    if (Test-Path $done) { Write-Host "[skip] $name"; return }
    Write-Host "[$(Get-Date -Format HH:mm:ss)] start $name"
    cmd /c "`"$py`" $($cmd -join ' ') > logs\$name.log 2>&1"
    if ($LASTEXITCODE -ne 0) { throw "$name failed (exit $LASTEXITCODE) - see logs\$name.log" }
    Write-Host "[$(Get-Date -Format HH:mm:ss)] done  $name"
}

Stage "eval_base"  "results\base\summary.json"        @("-m", "src.evaluate", "--model", "models\Qwen2.5-1.5B-Instruct", "--name", "base")
Stage "train_sft"  "checkpoints\sft\final"            @("-m", "src.train_sft")
Stage "eval_sft"   "results\sft\summary.json"         @("-m", "src.evaluate", "--model", "checkpoints\sft\final", "--name", "sft")
Stage "dpo_data"   "data\dpo_pairs.jsonl.done"        @("-m", "src.build_dpo_data")
if (-not (Test-Path "data\dpo_pairs.jsonl.done")) { New-Item "data\dpo_pairs.jsonl.done" | Out-Null }
Stage "train_dpo"  "checkpoints\dpo\final"            @("-m", "src.train_dpo")
Stage "eval_dpo"   "results\dpo\summary.json"         @("-m", "src.evaluate", "--model", "checkpoints\dpo\final", "--name", "dpo")
Stage "train_grpo" "checkpoints\grpo\final"           @("-m", "src.train_grpo")
Stage "eval_grpo"  "results\grpo\summary.json"        @("-m", "src.evaluate", "--model", "checkpoints\grpo\final", "--name", "grpo")
& $py -m src.compare
