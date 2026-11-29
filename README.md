# farol antigolpe

Verifique um boleto ou um Pix antes de pagar.

Projeto do [Hack Brasil 2026](https://hackbrasil.com/), trilha **Cibersegurança**.

**No ar:** https://project-5ad7775d-4962-452d-a49.web.app

![Tela inicial do farol antigolpe](docs/imagens/farol-computador.png)

---

## O problema

Golpe com boleto e Pix falso é dos mais comuns no Brasil. A pessoa recebe uma cobrança que parece de verdade, com logo, nome da empresa e valor certinho, e só descobre depois de pagar. Na hora de decidir, ela não tem a quem perguntar.

- Mais de **24 milhões de pessoas** caíram em golpes com Pix e boleto em um ano, com prejuízo de quase **R$ 29 bilhões** (Datafolha e Fórum Brasileiro de Segurança Pública, jul/2024 a jun/2025, via [InfoMoney](https://www.infomoney.com.br/?p=2564287)).
- Só os golpes via Pix tiraram **R$ 2,7 bilhões** do sistema bancário em 2024, 43% a mais que em 2023 (Febraban, via [Estado de Minas](https://www.em.com.br/mundo-corporativo/2026/07/amp/7471760-fenasbac-e-gasa-lancam-estudo-sobre-golpes-digitais.html)).
- **65% dos golpes com Pix** caem em contas de empresa, e não de pessoa física ([Finsiders Brasil](https://finsidersbrasil.com.br/estudos-e-relatorios/cresce-uso-de-contas-pj-em-golpes-com-pix-devolucao-de-dinheiro-cai/)). Por isso conferir só se "o nome parece de empresa" já não protege ninguém.

## O que o farol faz

A pessoa envia o print ou o PDF da cobrança, ou cola o código, e informa do que se trata (luz, água, compra, serviço). O farol compara isso com o que está **gravado no próprio código**:

- **Pix:** o tipo da chave combina com o tipo de cobrança? O código foi gerado por um sistema ou feito à mão? O valor bate?
- **Boleto de arrecadação** (contas e tributos): o setor gravado no código é o mesmo da conta? O valor escrito é o mesmo do código?
- **Boleto comum de banco:** o tipo de cobrança usa esse tipo de boleto? Valor e vencimento batem com o código?

O resultado é sempre um destes três: **sinais de golpe**, **sem sinais de golpe** ou **não foi possível verificar**. O farol nunca diz que algo é seguro nem afirma que é golpe, e não confirma quem recebe o dinheiro: esse nome só o app do banco informa.

Também tem:

- **Base do farol:** quando a verificação encontra sinais de golpe, o destino do pagamento é guardado em hash. Quem verificar outra cobrança com o mesmo destino recebe o alerta "Golpe parecido já identificado". O registro é automático e vale 90 dias.
- **FAQ:** cinco perguntas sobre o que fazer depois de pagar, com fonte e data de revisão.

O que ficou fora desta entrega: consulta à Receita Federal, jornada de pedido de dados, assistente, voz, relato e painel da equipe. As versões que tinham essas partes estão no histórico do repositório.

## Como testar

O site abre sem cadastro nem login. Para não precisar de uma cobrança de verdade, use um destes exemplos fictícios em "Verificar cobrança" e escolha "Luz":

- [conta de luz com boleto adulterado](https://project-5ad7775d-4962-452d-a49.web.app/exemplos/conta-energia-sul.png)
- [conta de luz com boleto que confere](https://project-5ad7775d-4962-452d-a49.web.app/exemplos/conta-energia-sul-correta.png)
- [conta de luz com Pix para chave de CPF](https://project-5ad7775d-4962-452d-a49.web.app/exemplos/conta-energia-sul-pix.png)

## Como funciona por dentro

```
navegador (public/)                         Google Cloud
──────────────────                          ────────────
print ou PDF → QR Code (jsQR), OCR (Tesseract) e PDF.js
dados pessoais escondidos no aparelho
        │
        │  /api/**  (mesmo domínio)
        ▼
Firebase Hosting ──────────────────────▶  Cloud Run: boleto-api (FastAPI)
                                            ├─ verificação por regras (Pix e boleto)
                                            └─ Firestore: base do farol e contadores
```

- A **leitura do arquivo** acontece toda no aparelho da pessoa: a imagem ou o PDF não saem dele. Para a API vão só o texto lido e os códigos.
- **Quem decide são regras fixas**, em `api/conferencia.py`, com teste automático. Não há IA nem consulta a serviços de fora no caminho da verificação.
- **Privacidade:** CPF, telefone, e-mail e cartão são escondidos antes de qualquer envio, e a API repete essa limpeza. Do que a pessoa envia, nada é guardado. O destino de um pagamento com sinais de golpe entra na base só como hash com sal (o sal fica no Secret Manager).

## Estrutura

```
api/                 back-end (FastAPI, Cloud Run)
  conferencia.py     motor de verificação do Pix e do boleto
  pix.py, boleto.py  leitura dos códigos, sem IA
  dados.py           base do farol e contadores (Firestore)
  faq.json           perguntas da FAQ
  main.py            rotas da API
  tests/             testes e amostras fictícias
public/              site (Firebase Hosting)
  app.js             jornada, textos finais e leitura no aparelho
  telas.js           telas geradas a partir do protótipo
tools/               gerador das telas e servidor local
docs/                protótipos, identidade visual e versões anteriores
infra/               Terraform do acesso do GitHub ao Google Cloud
.github/workflows/   CI e deploy automático
```

## Rodando localmente

**API**

```bash
cd api
pip install -r requirements-dev.txt
ESCUDO_FIRESTORE=0 python -m pytest tests -q                          # testes, com dados em memória
ESCUDO_FIRESTORE=0 FAROL_SAL=local uvicorn main:app --port 8080       # API local, sem Google Cloud
```

No Windows (PowerShell), os testes rodam com:

```powershell
$env:ESCUDO_FIRESTORE = "0"; python -m pytest tests -q
```

**Site**

```bash
python tools/servidor_local.py                                    # serve public/ e repassa /api/** para a API no ar
FAROL_API=http://127.0.0.1:8080 python tools/servidor_local.py    # ou para a API local
```

Se o protótipo mudar, as telas são geradas de novo com `python tools/gerar_telas.py`.

## Deploy

Tudo que chega na `main` é publicado sozinho pelo GitHub Actions:

| Workflow | Quando roda | O que faz |
|---|---|---|
| `ci.yml` | todo PR e push na `develop` | testes da API e checagem do site |
| `deploy-api.yml` | push na `main` mexendo em `api/` | testes e deploy no Cloud Run |
| `deploy-web.yml` | push na `main` mexendo em `public/` | deploy no Firebase Hosting e conferência dos arquivos publicados |

O GitHub entra no Google Cloud por Workload Identity Federation, sem nenhuma chave guardada no repositório. Detalhes em [`infra/README.md`](infra/README.md).

O trabalho do dia a dia vai para a `develop` por PR. A `main` só recebe o que já foi testado.

## Stack

Python 3.12 · FastAPI · Google Cloud Run · Firebase Hosting · Firestore · Secret Manager · PDF.js · Tesseract.js · jsQR · Terraform · GitHub Actions

## Time

Time **JRND**, "Tecnologia que transforma jornadas".

- Jailma Silva de Souza (líder)
- Ricardo Kerr
- Natália Campos
- Dalmo Henrique

## Licença

Código aberto sob a licença [MIT](LICENSE): pode usar, copiar e modificar, desde que mantenha o aviso de copyright.

As bibliotecas e fontes de terceiros copiadas para `public/` seguem as licenças delas. A lista, com a origem de cada uma, está em [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
