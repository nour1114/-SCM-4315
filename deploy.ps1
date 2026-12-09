
$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
$Namespace = "scm-4315"
$LogDirectory = Join-Path $ProjectRoot "logs"

New-Item -ItemType Directory -Force -Path $LogDirectory | Out-Null

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$LogFile = Join-Path $LogDirectory "cicd-$Timestamp.log"

$Version = $Timestamp
$ImageA = "scm-4315-service-a:$Version"
$ImageB = "scm-4315-service-b:$Version"

$TranscriptStarted = $false

function Invoke-Native {
    param(
        [string]$Command,
        [string[]]$Arguments
    )

    Write-Host "`n>>> $Command $($Arguments -join ' ')" -ForegroundColor Cyan

    & $Command @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "$Command failed with exit code $LASTEXITCODE"
    }
}

try {
    Set-Location $ProjectRoot

    Start-Transcript -Path $LogFile | Out-Null
    $TranscriptStarted = $true

    Write-Host "=== SCM-4315 CI/CD Pipeline ===" -ForegroundColor Green
    Write-Host "Version: $Version"

    # 1. Run automated tests
    Write-Host "`n=== STEP 1: RUN TESTS ===" -ForegroundColor Yellow
    Invoke-Native "python" @("-m", "pytest", "-v")

    # 2. Build Docker images
Write-Host "`n=== STEP 2: BUILD DOCKER IMAGES ===" -ForegroundColor Yellow

Invoke-Native "docker" @(
    "build", "-f", "Dockerfile.service_b",
    "-t", $ImageB, "."
)

Invoke-Native "docker" @(
    "build", "-f", "Dockerfile.service_a",
    "-t", $ImageA, "."
)

    # 3. Verify Kubernetes and Secret
    Write-Host "`n=== STEP 3: CHECK KUBERNETES ===" -ForegroundColor Yellow

    Invoke-Native "kubectl" @("cluster-info")
    Invoke-Native "kubectl" @(
        "get", "secret", "scm-4315-secrets",
        "-n", $Namespace
    )

    # 4. Apply Kubernetes configuration
    Write-Host "`n=== STEP 4: APPLY MANIFESTS ===" -ForegroundColor Yellow

    Invoke-Native "kubectl" @("apply", "-f", "k8s/namespace.yaml")
    Invoke-Native "kubectl" @("apply", "-f", "k8s/service-b-service.yaml")
    Invoke-Native "kubectl" @("apply", "-f", "k8s/service-b-deployment.yaml")
    Invoke-Native "kubectl" @("apply", "-f", "k8s/service-a-service.yaml")
    Invoke-Native "kubectl" @("apply", "-f", "k8s/service-a-deployment.yaml")

    # 5. Update deployments with the new image versions
    Write-Host "`n=== STEP 5: UPDATE DEPLOYMENTS ===" -ForegroundColor Yellow

    Invoke-Native "kubectl" @(
        "set", "image", "deployment/service-b",
        "service-b=$ImageB", "-n", $Namespace
    )

    Invoke-Native "kubectl" @(
        "set", "image", "deployment/service-a",
        "service-a=$ImageA", "-n", $Namespace
    )

    # 6. Wait for successful rollout
    Write-Host "`n=== STEP 6: VERIFY DEPLOYMENT ===" -ForegroundColor Yellow

    Invoke-Native "kubectl" @(
        "rollout", "status", "deployment/service-b",
        "-n", $Namespace, "--timeout=180s"
    )

    Invoke-Native "kubectl" @(
        "rollout", "status", "deployment/service-a",
        "-n", $Namespace, "--timeout=180s"
    )

    Invoke-Native "kubectl" @(
        "get", "pods", "-n", $Namespace, "-o", "wide"
    )

    Write-Host "`n=== PIPELINE COMPLETED SUCCESSFULLY ===" -ForegroundColor Green
    Write-Host "Log saved to: $LogFile"
}
catch {
    Write-Host "`n=== PIPELINE FAILED ===" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
finally {
    if ($TranscriptStarted) {
        Stop-Transcript | Out-Null
    }
}
