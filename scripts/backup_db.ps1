# scripts/backup_db.ps1
$toolsBin = "C:\Program Files\MongoDB\Tools\100\bin"
if ((Test-Path $toolsBin) -and ($env:Path -notlike "*$toolsBin*")) {
    $env:Path += ";$toolsBin"
}

$py = if (Test-Path ".\.venv\Scripts\python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }
$uri = & $py -c "from app.core.config import MONGO_URI; print(MONGO_URI)"

mongodump --uri="$uri" --db=sentiment_db --out="backup"
