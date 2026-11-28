# Infraestrutura (Terraform)

Aqui fica o que dá ao GitHub Actions acesso ao Google Cloud para publicar o farol:

- conta de serviço `github-deployer`, com os papéis mínimos para o deploy;
- Workload Identity Federation: o GitHub entra no Google com um token temporário, sem chave guardada no repositório. Só tokens vindos de `DalmoHenrique/farol-antigolpe-hackbrasil` são aceitos;
- as APIs necessárias ligadas no projeto.

O Cloud Run (`boleto-api`) e o Firebase Hosting não são criados aqui. Eles já existiam e continuam sendo publicados pelos workflows em `.github/workflows/`.

## Primeira vez

O estado do Terraform fica num bucket com versionamento. Ele é criado uma vez só:

```bash
gcloud storage buckets create gs://farol-antigolpe-tfstate-959305989499 \
  --location us-central1 --uniform-bucket-level-access --public-access-prevention
gcloud storage buckets update gs://farol-antigolpe-tfstate-959305989499 --versioning
```

## Aplicar

```bash
cd infra
export GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token)
terraform init
terraform plan -out plano.tfplan
terraform apply plano.tfplan
```

Depois, os valores de `terraform output` vão para as variáveis do repositório (Settings > Secrets and variables > Actions > Variables):

| Variável | Valor |
|---|---|
| `GCP_PROJECT_ID` | `project-5ad7775d-4962-452d-a49` |
| `GCP_REGION` | `us-central1` |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | saída `workload_identity_provider` |
| `GCP_SERVICE_ACCOUNT` | saída `deployer_service_account` |

Nenhum desses valores é segredo: sem um token do GitHub vindo deste repositório, eles não dão acesso a nada.
