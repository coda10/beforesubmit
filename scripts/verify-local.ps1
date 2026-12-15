param([switch]$SkipLiveModel)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$previousLiveSetting = [Environment]::GetEnvironmentVariable('BEFORESUBMIT_RUN_LIVE_MODEL')
$previousMongoSetting = [Environment]::GetEnvironmentVariable('MONGODB_URI')
Push-Location $projectRoot
try {
    Write-Host 'Checking the running local application...'
    conda run --no-capture-output -n beforesubmit python -c "import httpx; c=httpx.Client(trust_env=False,timeout=5); assert c.get('http://127.0.0.1:5173/api/health').status_code==200; assert c.get('http://127.0.0.1:5173/api/checklists').status_code==401; paths=c.get('http://127.0.0.1:8000/openapi.json').json()['paths']; assert '/api/checklists/generate' in paths; print('Frontend proxy, MongoDB, authentication boundary, and generation route: OK'); c.close()"
    if ($LASTEXITCODE -ne 0) { throw 'Local application check failed. Start the API, MongoDB, and frontend first.' }

    if ($SkipLiveModel) {
        Remove-Item Env:BEFORESUBMIT_RUN_LIVE_MODEL -ErrorAction SilentlyContinue
        Write-Host 'Real model check explicitly skipped.'
    } else {
        conda run --no-capture-output -n beforesubmit python -c "import httpx; r=httpx.get('http://127.0.0.1:8001/health',trust_env=False,timeout=5); r.raise_for_status(); print('Local vLLM: ready')"
        if ($LASTEXITCODE -ne 0) { throw 'Start the local vLLM service and wait for its health check before verification.' }
        $env:BEFORESUBMIT_RUN_LIVE_MODEL = '1'
    }

    Write-Host 'Running backend verification with disposable test accounts and databases...'
    # Keep disposable fixture databases local even when the app uses a remote
    # MongoDB URI in backend/.env. The running-app health check above still
    # exercises the application's actual configured connection.
    $env:MONGODB_URI = 'mongodb://127.0.0.1:27017'
    conda run --no-capture-output -n beforesubmit python -m unittest discover -s backend/tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Backend verification failed.' }

    Write-Host 'Running frontend interaction checks...'
    conda run --no-capture-output -n beforesubmit npm --prefix frontend run test
    if ($LASTEXITCODE -ne 0) { throw 'Frontend verification failed.' }

    Write-Host 'Checking TypeScript and the production build...'
    conda run --no-capture-output -n beforesubmit npm --prefix frontend run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }

    git -c "safe.directory=$projectRoot" diff --check
    if ($LASTEXITCODE -ne 0) { throw 'Git whitespace check failed.' }
    Write-Host 'Local automated verification passed. The manual browser walkthrough is documented separately.'
} finally {
    if ($null -eq $previousMongoSetting) {
        Remove-Item Env:MONGODB_URI -ErrorAction SilentlyContinue
    } else {
        $env:MONGODB_URI = $previousMongoSetting
    }
    if ($null -eq $previousLiveSetting) {
        Remove-Item Env:BEFORESUBMIT_RUN_LIVE_MODEL -ErrorAction SilentlyContinue
    } else {
        $env:BEFORESUBMIT_RUN_LIVE_MODEL = $previousLiveSetting
    }
    Pop-Location
}
