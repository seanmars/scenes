#!/usr/bin/env pwsh
#Requires -Version 7.0
# Pack models, textures, collision fields and light, then build the page.
# pwsh tools/pack-all.ps1 [building.glb] [cache folder] [page.html]
# PACK_JOBS sets how many steps run at the same time (default 2). Keep pack-all.sh in step with this file.

param(
    [Parameter(Position = 0)]
    [string]$Building = '../pantheon.glb',

    [Parameter(Position = 1)]
    [string]$Cache = 'assets/cache',

    [Parameter(Position = 2)]
    [string]$Page = 'dist/pantheon.html'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

function Invoke-Step {
    param(
        [Parameter(Mandatory)]
        [string]$Command,

        [Parameter(Mandatory)]
        [string[]]$Arguments
    )

    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command exited with code ${LASTEXITCODE}: $Command $($Arguments -join ' ')"
    }
}

function New-PackTask {
    param(
        [Parameter(Mandatory)]
        [string]$InputGlb,

        [Parameter(Mandatory)]
        [string]$Name,

        [Parameter(Mandatory)]
        [string]$Radius,

        [string]$Tint = ''
    )

    $modelArgs = @('tools/pack-model.mjs', "$Cache/$Name-model", "$Cache/$Name")
    $label = "pack $InputGlb $Name $Radius"
    if ($Tint) {
        $modelArgs += $Tint
        $label += " $Tint"
    }

    return @{
        Label = $label
        Steps = @(
            @{ Cmd = 'uv'; Args = @('run', 'tools/occlusion.py', $InputGlb, "$Cache/$Name-model", $Radius) }
            @{ Cmd = 'node'; Args = $modelArgs }
        )
    }
}

$webRoot = Split-Path -Parent $PSScriptRoot
$surroundings = 'assets/surroundings'
$jobs = if ($env:PACK_JOBS) { [int]$env:PACK_JOBS } else { 2 }

Push-Location $webRoot
try {
    New-Item -ItemType Directory -Path (Join-Path $Cache 'gi') -Force | Out-Null

    Invoke-Step 'uv' @('run', 'tools/export-dims.py')

    foreach ($script in @('occlusion', 'collision', 'pack-light')) {
        Invoke-Step 'uv' @('sync', '--quiet', '--script', "tools/$script.py")
    }

    $tasks = @(
        (New-PackTask $Building 'pantheon' '2.5')
        (New-PackTask "$surroundings/piazza.glb" 'piazza' '2.0' 'tinted')
        (New-PackTask "$surroundings/landscape.glb" 'landscape' '2.0' 'tinted')
        (New-PackTask "$surroundings/antiquity.glb" 'antiquity' '2.0' 'tinted')
        @{
            Label = "node tools/pack-textures.mjs $Cache/textures $Building"
            Steps = @(
                @{ Cmd = 'node'; Args = @('tools/pack-textures.mjs', "$Cache/textures", $Building) }
            )
        }
        @{
            Label = "uv run tools/collision.py $Cache/gi/collision $Building $surroundings/landscape.glb $surroundings/piazza.glb"
            Steps = @(
                @{ Cmd = 'uv'; Args = @('run', 'tools/collision.py', "$Cache/gi/collision", $Building, "$surroundings/landscape.glb", "$surroundings/piazza.glb") }
            )
        }
        @{
            Label = "uv run tools/collision.py $Cache/gi/collision-antiquity $Building $surroundings/landscape.glb $surroundings/antiquity.glb"
            Steps = @(
                @{ Cmd = 'uv'; Args = @('run', 'tools/collision.py', "$Cache/gi/collision-antiquity", $Building, "$surroundings/landscape.glb", "$surroundings/antiquity.glb") }
            )
        }
    )

    $failures = [System.Collections.Concurrent.ConcurrentBag[string]]::new()

    $tasks | ForEach-Object -ThrottleLimit $jobs -Parallel {
        Set-StrictMode -Version Latest
        $ErrorActionPreference = 'Stop'
        $PSNativeCommandUseErrorActionPreference = $true

        Set-Location $using:webRoot
        $task = $_
        $bag = $using:failures

        try {
            foreach ($step in $task.Steps) {
                $cmd = $step.Cmd
                $cmdArgs = $step.Args
                & $cmd @cmdArgs
                if ($LASTEXITCODE -ne 0) {
                    throw "Exit code $LASTEXITCODE"
                }
            }
        }
        catch {
            [Console]::Error.WriteLine("FAILED: $($task.Label)")
            $bag.Add($task.Label)
        }
    }

    if ($failures.Count -gt 0) {
        exit 1
    }

    Invoke-Step 'uv' @('run', 'tools/pack-light.py', "$Cache/gi", "$Cache/light", '24')
    Invoke-Step 'node' @('tools/build.mjs', $Page, $Cache)
}
finally {
    Pop-Location
}
