# Valores que vão para as variáveis do repositório no GitHub (Settings > Secrets and variables > Actions)

output "workload_identity_provider" {
  description = "GCP_WORKLOAD_IDENTITY_PROVIDER"
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "deployer_service_account" {
  description = "GCP_SERVICE_ACCOUNT"
  value       = google_service_account.deployer.email
}
