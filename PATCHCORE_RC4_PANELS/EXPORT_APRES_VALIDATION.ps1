param([string]$KiCadCli = "C:\Program Files\KiCad\9.0\bin\kicad-cli.exe", [switch]$ValidationManuelle)
$ErrorActionPreference = 'Stop'
if (-not $ValidationManuelle) { throw 'BLOQUE : qualifiez les PCB sources, remplissez les zones dans KiCad, enregistrez et validez les panneaux avant de relancer avec -ValidationManuelle.' }
if (-not (Test-Path $KiCadCli)) { throw "KiCad CLI introuvable : $KiCadCli" }
foreach ($l in @(2,4)) {
    $dir = Join-Path $PSScriptRoot "PANEL_${l}L"
    $pcb = Join-Path $dir "PATCHCORE_BANC_${l}L.kicad_pcb"
    $rpt = Join-Path $dir "DRC.rpt"
    & $KiCadCli pcb drc --exit-code-violations --output $rpt $pcb
    if ($LASTEXITCODE -ne 0) { throw "DRC en echec : $rpt" }
}
foreach ($l in @(2,4)) {
    $dir = Join-Path $PSScriptRoot "PANEL_${l}L"
    $pcb = Join-Path $dir "PATCHCORE_BANC_${l}L.kicad_pcb"
    $out = Join-Path $dir 'GERBERS_A_CONTROLER'
    if (Test-Path $out) { throw "Supprimez ou archivez l'ancien export : $out" }
    New-Item -ItemType Directory -Path $out | Out-Null
    $layers = if ($l -eq 4) {'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'} else {'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'}
    & $KiCadCli pcb export gerbers --layers $layers --output "$out/" $pcb
    if ($LASTEXITCODE -ne 0) { throw "Export Gerber en echec : $pcb" }
    & $KiCadCli pcb export drill --format excellon --excellon-separate-th --output "$out/" $pcb
    if ($LASTEXITCODE -ne 0) { throw "Export perçage en echec : $pcb" }
    Write-Host "Export a controler dans GerbView : $out"
}
