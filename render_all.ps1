# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

# render_all.ps1 — Launch all 7 phase renders in parallel
# Each phase uses one render worker and the CPU encoder so seven concurrent renders
# do not oversubscribe the CPU or exceed GPU encoder session limits.
# A single full render (python poc_helix_unfolding.py) is usually faster.
# Usage:  .\render_all.ps1            (all phases)
#         .\render_all.ps1 anatomy physiology   (specific phases only)

param(
    [Parameter(ValueFromRemainingArguments)]
    [string[]]$Phases
)

$allPhases = @('anatomy','physiology','tuning','dpoae','dance','credits','outro')
if ($Phases.Count -eq 0) { $Phases = $allPhases }

$python = (Get-Command python -CommandType Application -ErrorAction Stop).Source
$jobs = @()

foreach ($phase in $Phases) {
    Write-Host "Starting: --phase $phase" -ForegroundColor Cyan
    $jobs += Start-Process -FilePath $python `
        -ArgumentList "poc_helix_unfolding.py --phase $phase --workers 1 --encoder cpu" `
        -WorkingDirectory $PSScriptRoot `
        -PassThru
}

Write-Host "`n$($jobs.Count) renders launched. Waiting..." -ForegroundColor Yellow
$jobs | ForEach-Object { $_.WaitForExit() }

$failed = $jobs | Where-Object { $_.ExitCode -ne 0 }
if ($failed) {
    Write-Host "`nDone. $($failed.Count) failed:" -ForegroundColor Red
    $failed | ForEach-Object { Write-Host "  PID $($_.Id) exit=$($_.ExitCode)" -ForegroundColor Red }
} else {
    Write-Host "`nAll $($jobs.Count) phases completed successfully." -ForegroundColor Green
}
