<#
.SYNOPSIS
    AI-HMS Database Migration & Verification Runner for PostgreSQL 18
.DESCRIPTION
    Automates applying migrations, testing verification queries, or rolling back.
.PARAMETER Action
    The action to execute: 'apply' (default), 'verify', or 'rollback'.
.PARAMETER Host
    Database host (default: 127.0.0.1)
.PARAMETER Port
    Database port (default: 5432)
.PARAMETER Database
    Database name (default: ai_hms)
.PARAMETER User
    PostgreSQL user (default: postgres)
#>
[CmdletBinding()]
param(
    [ValidateSet("apply", "verify", "rollback")]
    [string]$Action = "apply",

    [string]$HostName = "127.0.0.1",
    [int]$Port = 5432,
    [string]$Database = "ai_hms",
    [string]$User = "postgres"
)

$PsqlPath = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
if (-not (Test-Path $PsqlPath)) {
    $found = Get-Command psql -ErrorAction SilentlyContinue
    if ($found) {
        $PsqlPath = $found.Source
    } else {
        Write-Error "psql.exe not found at $PsqlPath or in PATH."
        exit 1
    }
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

switch ($Action) {
    "apply" {
        Write-Host ">>> Applying all AI-HMS migrations..." -ForegroundColor Cyan
        $sqlFile = Join-Path $ScriptDir "apply_migrations.sql"
        & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $sqlFile
    }
    "verify" {
        Write-Host ">>> Running AI-HMS Database Verification Suite..." -ForegroundColor Green
        $sqlFile = Join-Path $ScriptDir "verify_database.sql"
        & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $sqlFile
    }
    "rollback" {
        Write-Warning ">>> Rolling back seed data and custom tables..."
        $rollbackModel = Join-Path $ScriptDir "rollback\U031_model_rollback.sql"
        $rollbackSurveillance = Join-Path $ScriptDir "rollback\U029_to_U030_infectious_diseases_rollback.sql"
        $rollbackCXR = Join-Path $ScriptDir "rollback\U028_chest_xray_imaging_rollback.sql"
        $rollbackMedQuAD = Join-Path $ScriptDir "rollback\U026_to_U027_medquad_rollback.sql"
        $rollbackSynthea = Join-Path $ScriptDir "rollback\U025_seed_synthea_cohort.sql"
        $rollbackSynopsis = Join-Path $ScriptDir "rollback\U018_to_U024_synopsis_gaps_rollback.sql"
        $rollbackSeed = Join-Path $ScriptDir "rollback\U017_seed_demo_data.sql"
        $rollbackSchema = Join-Path $ScriptDir "rollback\U003_to_U016_schema_rollback.sql"
        if (Test-Path $rollbackModel) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackModel
        }
        if (Test-Path $rollbackSurveillance) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackSurveillance
        }
        if (Test-Path $rollbackCXR) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackCXR
        }
        if (Test-Path $rollbackMedQuAD) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackMedQuAD
        }
        if (Test-Path $rollbackSynthea) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackSynthea
        }
        if (Test-Path $rollbackSynopsis) {
            & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackSynopsis
        }
        & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackSeed
        & $PsqlPath -h $HostName -p $Port -U $User -d $Database -f $rollbackSchema
    }
}
