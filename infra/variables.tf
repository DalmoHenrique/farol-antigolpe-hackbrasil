variable "project_id" {
  description = "Projeto do Google Cloud onde o farol está publicado"
  type        = string
  default     = "project-5ad7775d-4962-452d-a49"
}

variable "region" {
  description = "Região do Cloud Run"
  type        = string
  default     = "us-central1"
}

variable "github_repository" {
  description = "Repositório que pode publicar (dono/nome)"
  type        = string
  default     = "DalmoHenrique/farol-antigolpe-hackbrasil"
}

variable "api_service_account" {
  description = "Conta de serviço com que a API roda no Cloud Run (já existe)"
  type        = string
  default     = "boleto-api@project-5ad7775d-4962-452d-a49.iam.gserviceaccount.com"
}
