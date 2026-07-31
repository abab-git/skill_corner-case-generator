#requires -Version 7.0

[CmdletBinding()]
param(
    [Parameter(Position = 0, ValueFromRemainingArguments)]
    [string[]]$CommandArgs
)

$skillRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
if (-not $CommandArgs -or $CommandArgs.Count -lt 1) {
    throw 'Usage: run_with_env.ps1 SCRIPT [SCRIPT_ARGS...]'
}

$Script = $CommandArgs[0]
[string[]]$ScriptArgs = @()
if ($CommandArgs.Count -gt 1) {
    $ScriptArgs = $CommandArgs[1..($CommandArgs.Count - 1)]
}
$localEnv = Join-Path $skillRoot '.env'
$EnvFile = if (Test-Path -LiteralPath $localEnv) {
    $localEnv
} else {
    Join-Path $skillRoot '.env.example'
}
$resolvedEnv = (Resolve-Path -LiteralPath $EnvFile -ErrorAction Stop).Path
$config = @{}
foreach ($rawLine in Get-Content -LiteralPath $resolvedEnv -Encoding utf8) {
    $line = $rawLine.Trim()
    if (-not $line -or $line.StartsWith('#')) {
        continue
    }
    $parts = $line.Split('=', 2)
    if ($parts.Count -ne 2) {
        throw "Invalid .env line: $rawLine"
    }
    $key = $parts[0].Trim()
    $value = $parts[1].Trim().Trim('"').Trim("'")
    $config[$key] = $value
    [Environment]::SetEnvironmentVariable($key, $value, 'Process')
}

$condaEnv = $config['CORNER_CASE_CONDA_ENV']
if (-not $condaEnv) {
    $condaEnv = 'corner-case-data-generator-mvp'
}

$scriptPath = if ([IO.Path]::IsPathRooted($Script)) {
    $Script
} else {
    Join-Path $skillRoot $Script
}
$scriptPath = (Resolve-Path -LiteralPath $scriptPath -ErrorAction Stop).Path

& conda run --name $condaEnv --no-capture-output python $scriptPath @ScriptArgs
exit $LASTEXITCODE
