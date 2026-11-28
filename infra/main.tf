# Acesso do GitHub Actions ao Google Cloud, sem nenhuma chave guardada.
#
# O GitHub gera um token OIDC a cada execução. O Workload Identity Federation troca esse token
# por uma credencial temporária da conta de serviço github-deployer, mas só se o token vier
# deste repositório. A API (Cloud Run) e o site (Firebase Hosting) continuam sendo publicados
# pelos workflows; aqui fica só o que dá acesso a eles.

data "google_project" "this" {}

locals {
  # Conta padrão que o Cloud Build usa para montar a imagem no "gcloud run deploy --source"
  build_service_account = "${data.google_project.this.number}-compute@developer.gserviceaccount.com"

  apis = [
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "run.googleapis.com",
    "cloudbuild.googleapis.com",
    "artifactregistry.googleapis.com",
    "firebasehosting.googleapis.com",
  ]

  # Papéis mínimos para publicar a API pelo código-fonte e o site no Hosting
  deployer_roles = [
    "roles/run.admin",                         # criar revisões do boleto-api
    "roles/cloudbuild.builds.editor",          # disparar o build da imagem
    "roles/artifactregistry.writer",           # gravar a imagem
    "roles/storage.admin",                     # enviar o código para o bucket do build
    "roles/logging.viewer",                    # acompanhar o log do build
    "roles/serviceusage.serviceUsageConsumer", # usar as APIs do projeto
    "roles/firebasehosting.admin",             # publicar o site
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "deployer" {
  account_id   = "github-deployer"
  display_name = "GitHub Actions (deploy do farol)"
  description  = "Usada só pelos workflows do repositório ${var.github_repository}"
}

resource "google_project_iam_member" "deployer" {
  for_each = toset(local.deployer_roles)
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.deployer.email}"
}

# O deploy precisa "agir como" a conta da API (para manter a mesma identidade no Cloud Run)
# e como a conta do Cloud Build (para montar a imagem).
resource "google_service_account_iam_member" "act_as_api" {
  service_account_id = "projects/${var.project_id}/serviceAccounts/${var.api_service_account}"
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deployer.email}"
}

resource "google_service_account_iam_member" "act_as_build" {
  service_account_id = "projects/${var.project_id}/serviceAccounts/${local.build_service_account}"
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.deployer.email}"
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github-oidc"
  display_name                       = "GitHub OIDC"

  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.ref"        = "assertion.ref"
  }

  # Só aceita tokens vindos deste repositório
  attribute_condition = "assertion.repository == \"${var.github_repository}\""

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# Qualquer workflow do repositório pode virar o github-deployer.
# Quem limita o deploy à branch main são os próprios workflows (e o environment "production").
resource "google_service_account_iam_member" "wif" {
  service_account_id = google_service_account.deployer.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository/${var.github_repository}"
}
