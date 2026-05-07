# cmp-pc-helm-chart

![Version: 6.1.3-pc](https://img.shields.io/badge/Version-6.1.3--pc-informational?style=flat-square) ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square)

Base Helm chart for the Cloud Media Platform Private Cloud

## External Secrets

The External Secrets Operator can be easily configured to use Azure Key Vault as a secret provider.

```yaml
cmp-helm-chart:
  externalSecrets:
    azureVaultURL: "https://my-kv.vault.azure.net/"
    secrets:
      service-abc-external-secrets:
        data:
          - secretKey: ENV_VAR_1
            remoteRef:
              key: key-vault-secret-1
              property: FOO
          - secretKey: ENV_VAR_2
            remoteRef:
              key: key-vault-secret-1
              property: BAR
          - secretKey: ACCESS_TOKEN
            remoteRef:
              key: key-vault-secret-2
```

The snippet above shows how to configure the External Secrets Operator to:
- Read secrets from the `my-kv` Azure Key Vault.
- Creates a single [SecretStore](https://external-secrets.io/latest/api/secretstore/) for accessing the `my-kv` Azure Key Vault.
- Creates a list of [ExternalSecret](https://external-secrets.io/latest/api/externalsecret/) (`cmp-helm-chart.externalSecrets.secrets`) for fetching and transform the secret's data and saved it as a Kubernetes Secret.
- Maps the `key-vault-secret-1` secret's `FOO` and `BAR` property to the `ENV_VAR_1` and `ENV_VAR_2` keys in the Kubernetes Secret.
- Maps the `key-vault-secret-2` secret's value to the `ACCESS_TOKEN` key in the Kubernetes Secret.

**Notes:** If the `property` field is not specified, the entire secret value will be saved in the Kubernetes Secret. Use this for secrets that are not JSON objects.

### Resulting Kubernetes Secret

```yaml
# service-abc-external-secrets
apiVersion: v1
kind: Secret
metadata:
  name: service-abc-external-secrets
  namespace: default
type: Opaque
data:
  ENV_VAR_1: <base64-encoded-value> # FOO property from key-vault-secret-1
  ENV_VAR_2: <base64-encoded-value> # BAR property from key-vault-secret-1
  ACCESS_TOKEN: <base64-encoded-value> # key-vault-secret-2
```

## Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| affinity | object | `{}` | See [documentation](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#affinity-and-anti-affinity) |
| autoscaling.behavior | object | `{}` | Used to override the default HPA behavior |
| autoscaling.enabled | bool | `false` | If enabled, will create a Horizontal Pod Autoscaler (HPA). `replicaCount` will be used when disabled. |
| autoscaling.keda.advanced | object | `{}` | Optional. Section to specify [advanced](https://github.com/kedacore/keda-docs/blob/main/content/docs/2.0/concepts/scaling-deployments.md) options |
| autoscaling.keda.enabled | bool | `false` | Enables [keda](https://keda.sh) autoscaler. It will create one `ScaledObject` and many `TriggerAuthentication` (`autoscaling.keda.triggerAuths`). If keda is enabled, must set `autoscaling.enabled` to false. |
| autoscaling.keda.maxReplicas | int | `3` | Maximum number of replicas to scale up to |
| autoscaling.keda.minReplicas | int | `1` | Minimum number of replicas to scale down to. Can scale down to zero. |
| autoscaling.keda.pollingInterval | int | `30` | This is the interval (in seconds) to check each trigger on |
| autoscaling.keda.scaleTargetRef | string | Defaults to the name of the chart | Reference to the target resource to scale. In most cases this will be a Deployment |
| autoscaling.keda.triggerAuths | list | `[]` | [TriggerAuthentication](https://keda.sh/docs/latest/concepts/authentication/) allows you to describe authentication parameters. Each item in the list needs a `name` and a `podIdentityProvider`. |
| autoscaling.keda.triggers | list | `[]` | List of [triggers](https://keda.sh/docs/2.11/scalers/) to activate scaling of the target resource |
| autoscaling.maxReplicas | int | `2` | Maximum number of replicas to scale up to. |
| autoscaling.metrics | list | `[]` | Required. Metrics to use for autoscaling. |
| autoscaling.minReplicas | int | `1` | Minimum number of replicas to scale down to. Value can't be lower than 1. |
| azureWorkloadIdentity.enabled | bool | `false` | Control whether Azure Workload Identity is to be used for the service. |
| backendConfig.annotations | object | `{}` |  |
| backendConfig.enabled | bool | `false` | If enabled, will create a GCP BackendConfig resource. See [BackendConfig](https://cloud.google.com/kubernetes-engine/docs/how-to/ingress-configuration) |
| backendConfig.spec | object | `{}` |  |
| cloudProvider | string | `"gcp"` | The cloud provider to use. Allowed values: `gcp` or `azure`. |
| cloudSqlSidecar.cpu | string | `"300m"` |  |
| cloudSqlSidecar.credentialsSecretName | string | `"cloudsql"` |  |
| cloudSqlSidecar.enabled | bool | `false` | If enabled, will inject a GCP `cloud_sql_proxy` sidecar in the Pod. See [documentation](https://cloud.google.com/sql/docs/mysql/connect-kubernetes-engine) |
| cloudSqlSidecar.image | string | `"gcr.io/cloudsql-docker/gce-proxy:1.31.2-alpine"` |  |
| cloudSqlSidecar.instanceList | string | `""` | Specify the CloudSQL Instance List to be used by `cloud_sql_proxy` |
| cloudSqlSidecar.memory | string | `"512Mi"` |  |
| clusterRole.annotations | object | `{}` |  |
| clusterRole.create | bool | `false` | If enabled, will create a ClusterRole. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-and-clusterrole) |
| clusterRole.name | string | `""` |  |
| clusterRole.rules | list | `[]` | Add rules to the ClusterRole. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-examples) |
| clusterRoleBinding.annotations | object | `{}` |  |
| clusterRoleBinding.create | bool | `false` | If enabled, will create a ClusterRoleBinding. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#rolebinding-and-clusterrolebinding) |
| clusterRoleBinding.name | string | `""` |  |
| clusterRoleBinding.roleRef | object | `{}` |  |
| clusterRoleBinding.subjects | list | `[]` | Subjects to bind. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#referring-to-subjects) |
| configMaps | object | `{}` | List of ConfigMaps to create. Each key will be the name of the ConfigMap and the value will be an object with a single key, `data`, containing a list of `key` and `value` pairs. |
| cronJob.concurrencyPolicy | string | `""` | Optional field that specifies how to treat concurrent executions of a Job. Allowed values are: `Allow`, `Forbid` or `Replace` |
| cronJob.enabled | bool | `false` | If enabled, will create a CronJob. |
| cronJob.env | list | `[]` |  |
| cronJob.envFrom | list | `[]` | Allows you to set environment variables for a container by referencing either a ConfigMap or a Secret. See [documentation](https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/) |
| cronJob.initContainers | list | `[]` | See [documentation](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/) |
| cronJob.livenessProbe | object | `{}` | Command to check if a container is live. It is used to know when to restart a container. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| cronJob.readinessProbe | object | `{}` | Command to check if a container is ready and responsive. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| cronJob.restartPolicy | string | `""` | Optional field that specifies how to treat failed executions of a Job. Allowed values are: `OnFailure`, `Never` |
| cronJob.schedule | string | `""` | The schedule in [Cron format](https://crontab.guru/) |
| cronJob.volumeMounts | list | `[]` |  |
| dbMigration.args | list | `[]` |  |
| dbMigration.command | list | `[]` |  |
| dbMigration.enabled | bool | `false` | If enabled, will run the command specified in `command` and `args` to perform a database migration in a separate Kubernetes job before deploying the app. |
| dbMigration.timeout | int | `30` | The maximum time in seconds to wait for a db migration to complete. |
| deployment.additionalLabels | object | `{}` | Additional labels set for the deployment |
| deployment.additionalTemplateLabels | object | `{}` | Additional labels set for the template |
| deployment.args | list | `[]` |  |
| deployment.enabled | bool | `true` | If enabled, will create a Deployment for your application. |
| deployment.env | list | `[]` |  |
| deployment.envFrom | list | `[]` | Allows you to set environment variables for a container by referencing either a ConfigMap or a Secret. See [documentation](https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/) |
| deployment.initContainers | list | `[]` | See [documentation](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/) |
| deployment.livenessProbe | object | `{}` | Command to check if a container is live. It is used to know when to restart a container. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| deployment.ports[0].containerPort | int | `80` |  |
| deployment.ports[0].name | string | `"http"` |  |
| deployment.ports[0].protocol | string | `"TCP"` |  |
| deployment.readinessProbe | object | `{}` | Command to check if a container is ready and responsive. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| deployment.terminationGracePeriodSeconds | int | `30` | Provides the amount of grace time prior to the container being forcibly terminated when marked for deletion or restarted. It can't be lower than 1 second. |
| deployment.volumeMounts | list | `[]` |  |
| disruptionBudget.enabled | bool | `false` | If enabled, will create a `PodDisruptionBudget` resource. See [PodDisruptionBudget](https://kubernetes.io/docs/tasks/run-application/configure-pdb/) |
| disruptionBudget.minAvailable | int | `1` | Minimum number of pods that must still be available after the eviction, even in the absence of the evicted pod. |
| externalSecrets.azureVaultURL | string | `""` | Required if `cloudProvider` is `azure` |
| externalSecrets.enabled | bool | `false` | If enabled, will create a `SecretStore` and many `ExternalSecret`. See [ExternalSecrets](https://external-secrets.io/latest/) for details |
| externalSecrets.projectId | string | `""` | Required if `cloudProvider` is `gcp` |
| externalSecrets.secrets | object | `{}` | List of external secrets to create. Each key will be the name of the `ExternalSecret` and the value will be an object with a single key, `data`, containing a list of `secretKey` and `remoteRef` pairs. Where `secretKey` will be the name of each key within the Secret and `remoteRef` will be the reference to the secret within the Key Vault (`ExternalSecret`). |
| fullnameOverride | string | `"cmp-service"` | Overrides the name of the Chart, which will be used to create Kubernetes resources |
| hostname | object | `{}` | Can be used to specify a different hostname. See [documentation](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/#pod-s-hostname-and-subdomain-fields) |
| image.pullPolicy | string | `"IfNotPresent"` | Allowed values: `IfNotPresent`, `Always` or `Never`. |
| image.repository | string | `nil` | Required. The image repository to pull from. |
| image.tag | string | `"nonexistent-image-tag"` |  |
| imagePullSecrets | list | `[]` | To pull the image from a private registry k8s should get the credentials from a Secret. |
| ingress | object | `{}` | Ingresses to create |
| istio.destinationRule.enabled | bool | `false` | If enabled, a [DestinationRule](https://istio.io/latest/docs/reference/config/networking/destination-rule/) is created that defines policies applied to traffic after routing has occurred |
| istio.destinationRule.subsets | string | `nil` |  |
| istio.destinationRule.trafficPolicy.tls.mode | string | `nil` |  |
| istio.destinationRule.trafficPolicy.upgradeToHttp2 | bool | `true` |  |
| istio.peerAuthentication.enabled | bool | `false` | If enabled, a [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/) is created that sets if mTLS is required between the sidecars |
| istio.peerAuthentication.filterByAppLabel | bool | `true` |  |
| istio.peerAuthentication.mtls.mode | string | `nil` |  |
| istio.peerAuthentication.portLevelMtls | object | `{}` |  |
| istio.virtualService.enabled | bool | `false` | If enabled, a [VirtualService](https://istio.io/latest/docs/reference/config/networking/virtual-service/) is created that defines traffic routing when a host is addressed. |
| istio.virtualService.http | list | `[]` |  |
| istio.virtualService.tcp | list | `[]` |  |
| job.args | list | `[]` | Defines the [arguments](https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/#define-a-command-and-arguments-when-you-create-a-pod) to execute when running the pod |
| job.enabled | bool | `false` | If enabled, will create a Job. |
| job.envFrom | list | `[]` | Allows you to set environment variables for a container by referencing either a ConfigMap or a Secret. See [documentation](https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/) |
| nodeSelector | object | `{}` | See [documentation](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/#nodeselector) |
| overprovisioning | list | `[]` | Define a list of overprovisioning resources |
| podAnnotations | object | `{}` |  |
| podMonitor.enabled | bool | `false` | If enabled, will create a `PodMonitor` so External Metrics are scraped by the Prometheus Operator |
| podMonitor.endpoints | list | `[]` | Endpoints used by the `PodMonitor`. |
| podMonitor.namespaceSelector | object | `{"matchNames":["default"]}` | Namespace selector used by the `PodMonitor`. |
| podSecurityContext | object | `{}` | See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/). |
| pv.accessMode | string | `""` | The Persistent Volume access mode, can be `ReadWriteOnce`, `ReadOnlyMany`, `ReadWriteMany` or `ReadWriteOncePod` |
| pv.className | string | `""` | Optional value that allow specifying the type of storage to use for a claim. See [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/#provisioner) |
| pv.enabled | bool | `false` | If enabled, will create a `PV` resource. See [PV](https://kubernetes.io/docs/concepts/storage/persistent-volumes/). |
| pv.name | string | `""` |  |
| pv.nfs | object | `{}` | Optional value that allow specifying Network File System (`NFS`) storage attributes. E.g. `server` and `path`. |
| pv.reclaimPolicy | string | `""` | Optional value that determines the action to be taken when a `PV` is released by a `PVC`. Current reclaim policies are `Retain`, `Recycle` or `Delete`. |
| pv.storage | string | `""` | Amount of storage capacity to request for the `PV`. E.g. `10Gi`, `500Mib`. |
| pv.volumeMode | string | `""` | Optional value that allow specifying the Volume Mode to indicate the consumption of the volume as either a `Filesystem` or `Block` device. |
| pvc.accessMode | string | `""` | The Persistent Volume access mode, can be `ReadWriteOnce`, `ReadOnlyMany`, `ReadWriteMany` or `ReadWriteOncePod`. |
| pvc.className | string | `""` | Optional value that allow specifying the type of storage to use for a claim. See [StorageClass](https://kubernetes.io/docs/concepts/storage/storage-classes/#provisioner) |
| pvc.enabled | bool | `false` | If enabled, will create a `PVC` resource. See [PVC](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims) |
| pvc.name | string | `""` |  |
| pvc.selector | object | `{}` | PVC can specify a label selector to further filter the set of volumes. Only the volumes whose labels match the selector can be bound to the claim. |
| pvc.storage | string | `""` | Amount of resources to request for the storage. E.g. `10Gi`, `500Mib`. |
| pvc.volumeMode | string | `""` | Optional value that allow specifying the Volume Mode to indicate the consumption of the volume as either a `Filesystem` or `Block` device. |
| pvc.volumeName | string | `""` | Optional value that allow specifying the name of the [PV](https://kubernetes.io/docs/concepts/storage/persistent-volumes/). This should bind new `PVC` to existing `PV`. |
| replicaCount | int | `1` | Number of replicas to deploy |
| resources | object | `{}` | Define the resources to request or limit for the container. See [documentation](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/). |
| role.annotations | object | `{}` |  |
| role.create | bool | `false` | If enabled, will create a Role. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-and-clusterrole) |
| role.name | string | `""` |  |
| role.rules | list | `[]` | Add rules to the Role. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-examples) |
| roleBinding.annotations | object | `{}` |  |
| roleBinding.create | bool | `false` | If enabled, will create a RoleBinding. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#rolebinding-and-clusterrolebinding) |
| roleBinding.name | string | `""` |  |
| roleBinding.roleRef | object | `{}` |  |
| roleBinding.subjects | list | `[]` | Subjects to bind. See [documentation](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#referring-to-subjects) |
| secrets | object | `{}` | List of Secrets to create. Each key will be the name of the Secrets and the value will be an object with a single key, `data`, containing a list of `key` and `value` pairs. |
| securityContext | object | `{}` | See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/). |
| service.enabled | bool | `true` |  |
| service.ports[0].name | string | `"http"` |  |
| service.ports[0].port | int | `80` |  |
| service.ports[0].protocol | string | `"TCP"` |  |
| service.type | string | `"ClusterIP"` |  |
| serviceAccount.annotations | object | `{}` | Defines the SA annotations. New annotations will be added to the default annotations. |
| serviceAccount.create | bool | `false` | If enabled, will create a Service Account (SA) |
| serviceAccount.name | string | `""` | The name of the Service Account to use. If not set and `serviceAccount.create` is true, a name is generated using the template fullname |
| serviceMonitor.enabled | bool | `false` | If enabled, will create a `ServiceMonitor` so that Metrics are scraped by the Prometheus Operator. |
| serviceMonitor.endpoints | list | `[]` | Endpoints used by the `ServiceMonitor` monitor. |
| serviceMonitor.namespaceSelector | object | `{}` | Namespace selector used by the `ServiceMonitor` monitor. |
| sidecarContainers.containers | list | `[]` | List of sidecar containers to create. Make sure to provide a valid `container` definition for each item, this is not validated before rendering the template. |
| sidecarContainers.enabled | bool | `false` | Enable it to create a list of sidecar containers. |
| statefulSet.additionalLabels | object | `{}` | Additional labels set for the statefulSet |
| statefulSet.additionalTemplateLabels | object | `{}` | Additional labels set for the template |
| statefulSet.args | list | `[]` |  |
| statefulSet.enabled | bool | `false` | If enabled, will create a StatefulSet. |
| statefulSet.env | list | `[]` |  |
| statefulSet.envFrom | list | `[]` | Allows you to set environment variables for a container by referencing either a ConfigMap or a Secret. See [documentation](https://kubernetes.io/docs/tasks/inject-data-application/define-environment-variable-container/) |
| statefulSet.initContainers | list | `[]` | See [documentation](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/) |
| statefulSet.livenessProbe | object | `{}` | Command to check if a container is live. It is used to know when to restart a container. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| statefulSet.ports[0].containerPort | int | `80` |  |
| statefulSet.ports[0].name | string | `"http"` |  |
| statefulSet.ports[0].protocol | string | `"TCP"` |  |
| statefulSet.readinessProbe | object | `{}` | Command to check if a container is ready and responsive. See [documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) |
| statefulSet.volumeMounts | list | `[]` |  |
| tolerations | list | `[]` | See [documentation](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) |
| volumeClaimTemplates | list | `[]` | Provide stable storage using PersistentVolumes provisioned by a PersistentVolume Provisioner. |
| volumes | list | `[]` | Define a volume for the pod. See [documentation](https://kubernetes.io/docs/concepts/storage/volumes/) |
| workloadIdentity.enabled | bool | `false` | Control whether GCP Workload Identity is to be used for the service. If set to `true`, will remove GCP credentials from Cloud SQL Proxy. |

----------------------------------------------
Autogenerated from chart metadata using [helm-docs v1.11.0](https://github.com/norwoodj/helm-docs/releases/v1.11.0)
