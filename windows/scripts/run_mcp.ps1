param(
    [ValidateSet("stdio", "streamable-http")][string]$Transport = "stdio",
    [ValidateRange(1, 65535)][int]$Port = 8765,
    [string]$Token,
    [switch]$ReadOnly
)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$arguments = @("-m", "wordflow.mcp_server", "--transport", $Transport, "--port", $Port)
if ($ReadOnly) { $arguments += "--read-only" }
$previousToken = $env:WORDFLOW_MCP_TOKEN
Push-Location -LiteralPath $repo
try {
    if ($Token) { $env:WORDFLOW_MCP_TOKEN = $Token }
    & (Join-Path $repo ".venv\Scripts\python.exe") @arguments
    $result = $LASTEXITCODE
} finally {
    $env:WORDFLOW_MCP_TOKEN = $previousToken
    Pop-Location
}
exit $result
