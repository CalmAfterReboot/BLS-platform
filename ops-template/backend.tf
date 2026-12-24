# State lives on the runner (under PIPELINE_HOME) until the new Azure tenant
# exists, then moves to Azure Storage with `tofu init -migrate-state`.
terraform {
  backend "local" {}
}
