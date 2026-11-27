# Wait for a GRPO run on Modal to finish, then download its logs, stats and final model, and print the
# training curve. Usage: cloud\fetch_modal_run.ps1 b_grpo_s1_lr3e-6 [max wait minutes]
param([string]$Name, [int]$MaxMinutes = 50)
$env:PYTHONIOENCODING = "utf-8"
Set-Location "C:\Users\cdaka\Documents\Projects\LanguageModelling"
$done = $false
for ($i = 0; $i -lt $MaxMinutes -and -not $done; $i++) {
    $l = (modal volume ls grpo-out "out/eval/$Name" 2>&1 | Out-String)
    if ($l -match "summary.json") { $done = $true } else { Start-Sleep -Seconds 60 }
}
"$Name finished=$done at $(Get-Date -Format HH:mm:ss)"
if (-not $done) { exit 0 }
modal volume get grpo-out "out/$Name/train.log" "study\logs\modal_${Name}_train.log" --force 2>&1 | Out-Null
modal volume get grpo-out "out/$Name/train_stats.json" "study\logs\modal_${Name}_train_stats.json" --force 2>&1 | Out-Null
modal volume get grpo-out "out/eval/$Name/summary.json" "study\logs\modal_${Name}_val.json" --force 2>&1 | Out-Null
$t = Get-Content "study\logs\modal_${Name}_train.log" -Raw
foreach ($k in "rewards/correctness_reward/mean", "rewards/random_reward/mean", "kl", "completions/mean_length",
               "completions/hit_cap_ratio", "entropy") {
    $v = @([regex]::Matches($t, "'" + [regex]::Escape($k) + "': '([0-9.e+-]+)'") | ForEach-Object { [double]$_.Groups[1].Value })
    $c = $v.Count
    if ($c -ge 10) {
        $m = [int]($c / 2)
        "{0,-34} first5={1:N4} mid5={2:N4} last5={3:N4}" -f $k, (($v[0..4] | Measure-Object -Average).Average),
            (($v[($m - 2)..($m + 2)] | Measure-Object -Average).Average), (($v[($c - 5)..($c - 1)] | Measure-Object -Average).Average)
    }
}
$s = Get-Content "study\logs\modal_${Name}_val.json" -Raw | ConvertFrom-Json
"validation scored on Modal (repetition penalty {0}): {1:P1}, mean tokens {2:N0}" -f $s.repetition_penalty, $s.gsm8k_val.accuracy, $s.gsm8k_val.mean_tokens
$st = Get-Content "study\logs\modal_${Name}_train_stats.json" -Raw | ConvertFrom-Json
"lr {0}  train minutes {1:N1}  hit cap {2} of {3}" -f $st.lr, ($st.train_seconds / 60), $st.group_stats.hit_cap, $st.group_stats.completions
New-Item -ItemType Directory -Force "study\ckpt\$Name" | Out-Null
modal volume get grpo-out "out/$Name/final" "study\ckpt\$Name" --force 2>&1 | Select-Object -Last 1
"model downloaded: $(Test-Path "study\ckpt\$Name\final\model.safetensors")"
