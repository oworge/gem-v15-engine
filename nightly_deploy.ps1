Set-Location "C:\Users\georg\gem-v15-live"
python .\update_daily.py
$rev = "v" + (Get-Date -Format "yyyyMMddHHmm")
gcloud run deploy gem-v15-engine --source . --region europe-west2 --revision-suffix=$rev --allow-unauthenticated --quiet
$dashUrl = "https://gem-v15-engine-165011471979.europe-west2.run.app/dashboard?v=" + $rev
& "C:\Users\georg\gem-v15-live\update_shortcut.ps1" -Url $dashUrl