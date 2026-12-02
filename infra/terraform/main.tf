# Инфраструктура как код: приложение + мониторинг + логи в Docker.
# Конфигурация мониторинга берётся из тех же файлов, что и в docker-compose.

locals {
  name       = "tm-${var.environment}"
  monitoring = "${path.module}/../../monitoring"

  images = {
    prometheus = "prom/prometheus:v3.16.0"
    grafana    = "grafana/grafana:13.3.2"
    loki       = "grafana/loki:3.7.11"
    alloy      = "grafana/alloy:v1.22.0"
    cadvisor   = "ghcr.io/google/cadvisor:v0.61.1"
  }
}

# ---------------- Сеть, тома, образы ----------------
resource "docker_network" "net" {
  name = "${local.name}-net"
}

resource "docker_volume" "prometheus" {
  name = "${local.name}-prometheus-data"
}

resource "docker_volume" "grafana" {
  name = "${local.name}-grafana-data"
}

resource "docker_image" "app" {
  count        = var.pull_app_image ? 1 : 0
  name         = var.app_image
  keep_locally = true
}

resource "docker_image" "stack" {
  for_each     = local.images
  name         = each.value
  keep_locally = true
}

# ---------------- Приложение ----------------
resource "docker_container" "app" {
  name    = "${local.name}-app"
  image   = var.pull_app_image ? docker_image.app[0].image_id : var.app_image
  restart = "unless-stopped"

  networks_advanced {
    name    = docker_network.net.id
    aliases = ["app"]
  }

  ports {
    internal = 5000
    external = var.ports.app
    ip       = var.bind_ip
  }
}

# ---------------- Метрики ----------------
resource "docker_container" "cadvisor" {
  name       = "${local.name}-cadvisor"
  image      = docker_image.stack["cadvisor"].image_id
  restart    = "unless-stopped"
  privileged = true

  networks_advanced {
    name    = docker_network.net.id
    aliases = ["cadvisor"]
  }

  devices {
    host_path = "/dev/kmsg"
  }

  dynamic "volumes" {
    for_each = {
      "/"               = "/rootfs"
      "/var/run"        = "/var/run"
      "/sys"            = "/sys"
      "/var/lib/docker" = "/var/lib/docker"
    }
    content {
      host_path      = volumes.key
      container_path = volumes.value
      read_only      = true
    }
  }
}

resource "docker_container" "prometheus" {
  name    = "${local.name}-prometheus"
  image   = docker_image.stack["prometheus"].image_id
  restart = "unless-stopped"
  command = [
    "--config.file=/etc/prometheus/prometheus.yml",
    "--storage.tsdb.retention.time=7d",
  ]

  networks_advanced {
    name    = docker_network.net.id
    aliases = ["prometheus"]
  }

  ports {
    internal = 9090
    external = var.ports.prometheus
    ip       = var.bind_ip
  }

  upload {
    file    = "/etc/prometheus/prometheus.yml"
    content = file("${local.monitoring}/prometheus/prometheus.yml")
  }

  upload {
    file    = "/etc/prometheus/alerts.yml"
    content = file("${local.monitoring}/prometheus/alerts.yml")
  }

  volumes {
    volume_name    = docker_volume.prometheus.name
    container_path = "/prometheus"
  }

  depends_on = [docker_container.app, docker_container.cadvisor]
}

# ---------------- Логи ----------------
resource "docker_container" "loki" {
  name    = "${local.name}-loki"
  image   = docker_image.stack["loki"].image_id
  restart = "unless-stopped"
  command = ["-config.file=/etc/loki/local-config.yaml"]

  networks_advanced {
    name    = docker_network.net.id
    aliases = ["loki"]
  }
}

resource "docker_container" "alloy" {
  name    = "${local.name}-alloy"
  image   = docker_image.stack["alloy"].image_id
  restart = "unless-stopped"
  command = ["run", "/etc/alloy/config.alloy"]

  networks_advanced {
    name = docker_network.net.id
  }

  upload {
    file    = "/etc/alloy/config.alloy"
    content = file("${local.monitoring}/alloy/config.alloy")
  }

  volumes {
    host_path      = "/var/run/docker.sock"
    container_path = "/var/run/docker.sock"
    read_only      = true
  }

  depends_on = [docker_container.loki]
}

# ---------------- Визуализация ----------------
resource "docker_container" "grafana" {
  name    = "${local.name}-grafana"
  image   = docker_image.stack["grafana"].image_id
  restart = "unless-stopped"

  env = [
    "GF_SECURITY_ADMIN_PASSWORD=${var.grafana_admin_password}",
    "GF_AUTH_ANONYMOUS_ENABLED=true",
    "GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer",
    "GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH=/var/lib/grafana/dashboards/taskmanager.json",
  ]

  networks_advanced {
    name    = docker_network.net.id
    aliases = ["grafana"]
  }

  ports {
    internal = 3000
    external = var.ports.grafana
    ip       = var.bind_ip
  }

  upload {
    file    = "/etc/grafana/provisioning/datasources/datasources.yml"
    content = file("${local.monitoring}/grafana/provisioning/datasources/datasources.yml")
  }

  upload {
    file    = "/etc/grafana/provisioning/dashboards/dashboards.yml"
    content = file("${local.monitoring}/grafana/provisioning/dashboards/dashboards.yml")
  }

  upload {
    file    = "/var/lib/grafana/dashboards/taskmanager.json"
    content = file("${local.monitoring}/grafana/dashboards/taskmanager.json")
  }

  volumes {
    volume_name    = docker_volume.grafana.name
    container_path = "/var/lib/grafana"
  }

  depends_on = [docker_container.prometheus, docker_container.loki]
}
