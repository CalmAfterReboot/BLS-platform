resource "azurerm_resource_group" "aks" {
  name     = "rg-bls-aks-demo"
  location = "uksouth"
}

resource "azurerm_kubernetes_cluster" "aks" {
  #checkov:skip=CKV_AZURE_141:Local admin account left on. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_6:API server open to any address. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_115:Cluster is not private. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_7:No network policy. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_116:No Azure Policy add-on. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_4:No Azure Monitor logging. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_171:No upgrade channel. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_170:Free tier, no uptime promise. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_232:System node also runs workloads. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_168:Fewer than 50 pods per node. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_226:Managed operating system disk. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_117:Platform managed disk keys. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_227:No host encryption. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV_AZURE_172:No secrets store driver. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  #checkov:skip=CKV2_AZURE_29:kubenet networking. Demo cluster no pipeline applies; accepted until it is rebuilt or removed
  name                = "bls-aks-demo"
  location            = azurerm_resource_group.aks.location
  resource_group_name = azurerm_resource_group.aks.name
  dns_prefix          = "bls-aks-demo"

  default_node_pool {
    name       = "system"
    node_count = 1
    vm_size    = "Standard_D2pls_v6"
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin = "kubenet"
  }
}
