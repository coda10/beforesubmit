param([string]$ProfileName = 'beforesubmit-iam')

$ErrorActionPreference = 'Stop'
$awsCommand = Get-Command aws -ErrorAction SilentlyContinue
$awsExecutable = if ($awsCommand) { $awsCommand.Source } else { $null }
if (-not $awsExecutable) {
    $awsCandidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Amazon\AWSCLIV2\aws.exe'),
        (Join-Path $env:ProgramFiles 'Amazon\AWSCLIV2\aws.exe')
    )
    $awsExecutable = $awsCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $awsExecutable) { throw 'AWS CLI v2 is not installed or could not be found.' }

& $awsExecutable --version
if ($LASTEXITCODE -ne 0) { throw 'AWS CLI could not run.' }
$profileNames = @(& $awsExecutable configure list-profiles)
if ($LASTEXITCODE -ne 0) { throw 'Could not list AWS profiles.' }
if ($ProfileName -notin $profileNames) {
    [pscustomobject]@{
        Profile = $ProfileName
        State = 'SignInRequired'
        NextStep = "aws configure --profile $ProfileName"
    }
    return
}

# Read-only identity verification. Never print configuration or credential files.
$identityJson = & $awsExecutable sts get-caller-identity --profile $ProfileName --output json --no-cli-pager
if ($LASTEXITCODE -ne 0) { throw 'Could not verify AWS identity. Sign in to the selected profile first.' }
$identity = ($identityJson -join "`n") | ConvertFrom-Json
[pscustomobject]@{
    Profile = $ProfileName
    State = 'Authenticated'
    AccountId = $identity.Account
    CallerArn = $identity.Arn
}
