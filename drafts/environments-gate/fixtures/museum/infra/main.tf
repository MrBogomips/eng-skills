terraform {
  required_providers {
    azurerm = {
      source = "hashicorp/azurerm"
    }
  }
}

provider "azurerm" {
  features {}
}

variable "db_password" {
  type    = string
  default = "example-db-password"
}

resource "azurerm_resource_group" "museum" {
  name     = "museum-prod"
  location = "westeurope"
}

resource "azurerm_postgresql_flexible_server" "tickets" {
  name                   = "museum-prod-db"
  resource_group_name    = azurerm_resource_group.museum.name
  location               = azurerm_resource_group.museum.location
  version                = "16"
  administrator_login    = "tickets"
  administrator_password = var.db_password
  sku_name               = "GP_Standard_D4s_v3"
  storage_mb             = 131072
}
