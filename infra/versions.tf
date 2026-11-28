terraform {
  required_version = ">= 1.6"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # O estado fica num bucket do próprio projeto, com versionamento ligado.
  # O bucket é criado uma vez, à mão (ver infra/README.md), antes do primeiro terraform init.
  backend "gcs" {
    bucket = "farol-antigolpe-tfstate-959305989499"
    prefix = "cicd"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
