#
#  Copyright (c) 2024 Bayerische Motoren Werke Aktiengesellschaft (BMW AG)
#
#  This program and the accompanying materials are made available under the
#  terms of the Apache License, Version 2.0 which is available at
#  https://www.apache.org/licenses/LICENSE-2.0
#
#  SPDX-License-Identifier: Apache-2.0
#
#  Contributors:
#      Bayerische Motoren Werke Aktiengesellschaft (BMW AG) - initial API and implementation
#
#

# HelloWorld Agent Deployment
resource "kubernetes_deployment" "helloworld-agent" {
  metadata {
    name      = "helloworld-agent"
    namespace = kubernetes_namespace.mxd-ns.metadata.0.name
    labels = {
      app = "helloworld-agent"
      App = "helloworld-agent"
    }
  }

  spec {
    replicas = 1
    selector {
      match_labels = {
        app = "helloworld-agent"
        App = "helloworld-agent"
      }
    }
    template {
      metadata {
        labels = {
          app = "helloworld-agent"
          App = "helloworld-agent"
        }
      }
      spec {
        container {
          name              = "agent"
          image             = "helloworld-agent:latest"
          image_pull_policy = "Never"

          port {
            container_port = 9999
            name           = "agent-port"
          }

          resources {
            requests = {
              cpu    = "100m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "512Mi"
            }
          }
        }
      }
    }
  }
}

# HelloWorld Agent Service
resource "kubernetes_service" "helloworld-agent" {
  metadata {
    name      = "helloworld-agent"
    namespace = kubernetes_namespace.mxd-ns.metadata.0.name
  }

  spec {
    selector = {
      app = kubernetes_deployment.helloworld-agent.metadata.0.labels.App
      App = kubernetes_deployment.helloworld-agent.metadata.0.labels.App
    }

    port {
      protocol    = "TCP"
      port        = 9999
      target_port = 9999
    }

    type = "ClusterIP"
  }
}

# HelloWorld API Deployment
resource "kubernetes_deployment" "helloworld-api" {
  metadata {
    name      = "helloworld-api"
    namespace = kubernetes_namespace.mxd-ns.metadata.0.name
    labels = {
      app = "helloworld-api"
      App = "helloworld-api"
    }
  }

  spec {
    replicas = 1
    selector {
      match_labels = {
        app = "helloworld-api"
        App = "helloworld-api"
      }
    }
    template {
      metadata {
        labels = {
          app = "helloworld-api"
          App = "helloworld-api"
        }
      }
      spec {
        container {
          name              = "api"
          image             = "helloworld-api:latest"
          image_pull_policy = "Never"

          port {
            container_port = 8000
            name           = "api-port"
          }

          resources {
            requests = {
              cpu    = "100m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "512Mi"
            }
          }
        }
      }
    }
  }
}

# HelloWorld API Service
resource "kubernetes_service" "helloworld-api" {
  metadata {
    name      = "helloworld-api"
    namespace = kubernetes_namespace.mxd-ns.metadata.0.name
  }

  spec {
    selector = {
      App = kubernetes_deployment.helloworld-api.metadata.0.labels.App
    }

    port {
      protocol    = "TCP"
      port        = 8000
      target_port = 8000
    }
    type = "ClusterIP"
  }
}

# Ingress for HelloWorld API (exposes /helloworld/* via nginx controller)
resource "kubernetes_ingress_v1" "helloworld-ingress" {
  metadata {
    name      = "helloworld-ingress"
    namespace = kubernetes_namespace.mxd-ns.metadata.0.name
    annotations = {
      "nginx.ingress.kubernetes.io/rewrite-target" = "/$2"
      "nginx.ingress.kubernetes.io/use-regex"      = "true"
    }
  }
  spec {
    ingress_class_name = "nginx"
    rule {
      host = var.ingress-host
      http {
        path {
          path = "/helloworld(/|$)(.*)"
          backend {
            service {
              name = kubernetes_service.helloworld-api.metadata.0.name
              port {
                number = 8000
              }
            }
          }
        }
      }
    }
  }
}
