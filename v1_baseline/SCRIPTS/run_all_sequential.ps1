$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

function Find-Vivado {
    $candidates = @(
        (Get-Command vivado.bat -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -ErrorAction SilentlyContinue),
        $(if ($env:XILINX_VIVADO) { Join-Path $env:XILINX_VIVADO 'bin\vivado.bat' }),
        'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat'
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) { return $c }
    }
    throw 'Vivado executable (vivado.bat) not found. Add Vivado bin to PATH or set XILINX_VIVADO.'
}

function Find-Python {
    foreach ($name in @('python', 'python3')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            try {
                & $cmd.Source -c "import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)" 2>$null
                if ($LASTEXITCODE -eq 0) { return $cmd.Source }
            } catch {}
        }
    }
    throw 'Working Python 3 interpreter not found.'
}

$Vivado = Find-Vivado
$Python = Find-Python
Write-Host "Using Vivado: $Vivado"
Write-Host "Using Python: $Python"

$Projects = Get-ChildItem -Path $Root -Directory -Filter 'ABM_*x*_F*' | Sort-Object Name
foreach ($proj in $Projects) {
    Write-Host "===== Running $($proj.Name) ====="
    Push-Location $proj.FullName
    try {
        & $Vivado -mode batch -source create_and_run.tcl -log "$($proj.Name).log" -journal "$($proj.Name).jou"
        if ($LASTEXITCODE -ne 0) {
            throw "Vivado failed for $($proj.Name) with exit code $LASTEXITCODE"
        }
    } finally {
        Pop-Location
    }
}

& $Python (Join-Path $Root 'aggregate_results.py')
if ($LASTEXITCODE -ne 0) {
    throw "aggregate_results.py failed with exit code $LASTEXITCODE"
}
