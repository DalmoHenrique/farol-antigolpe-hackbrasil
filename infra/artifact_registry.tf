# Repositório onde o "gcloud run deploy --source" guarda as imagens da API.
# Ele foi criado pelo primeiro deploy; aqui ele passa a ser gerenciado só para
# ganhar uma regra de limpeza. Cada deploy gera uma imagem nova, e sem limpeza
# elas se acumulam e começam a custar armazenamento.

import {
  to = google_artifact_registry_repository.cloud_run_source
  id = "projects/${var.project_id}/locations/${var.region}/repositories/cloud-run-source-deploy"
}

resource "google_artifact_registry_repository" "cloud_run_source" {
  repository_id = "cloud-run-source-deploy"
  location      = var.region
  format        = "DOCKER"
  description   = "Cloud Run Source Deployments"

  cleanup_policy_dry_run = false

  # Guarda as 5 imagens mais recentes (dá para voltar até 5 versões da API)...
  cleanup_policies {
    id     = "manter-ultimas-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  # ...e apaga o resto. A regra de manter tem prioridade sobre a de apagar.
  cleanup_policies {
    id     = "apagar-antigas"
    action = "DELETE"
    condition {
      tag_state = "ANY"
    }
  }

  lifecycle {
    ignore_changes = [labels, vulnerability_scanning_config]
  }
}
