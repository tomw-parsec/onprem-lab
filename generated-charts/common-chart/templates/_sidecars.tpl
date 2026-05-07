{{ define "cmp-helm-chart.cloudSqlSidecar.container" }}
- name: cloudsql-proxy
  image: {{ default "gcr.io/cloudsql-docker/gce-proxy:1.31.2-alpine" .Values.cloudSqlSidecar.image }}
  lifecycle:
    postStart:
      exec:
        command:
          - "sleep"
          - "2"
  {{- if .Values.workloadIdentity.enabled }}
  command: [
           {{- if .CloudSqlSidecarTimeoutEnabled }}
           "timeout", "{{ .CloudSqlSidecarTimeoutSeconds }}",
           {{- end -}}
           "/cloud_sql_proxy",
           "--term_timeout=30s",
           "-instances={{ .Values.cloudSqlSidecar.instanceList }}"]
  {{- else -}}
  command: [ 
           {{- if .CloudSqlSidecarTimeoutEnabled }}
           "timeout", "{{ .CloudSqlSidecarTimeoutSeconds }}", 
           {{- end }}
           "/cloud_sql_proxy",
           "--term_timeout=30s",
           "-credential_file=/secrets/cloudsql/credentials.json"
           "-instances={{ .Values.cloudSqlSidecar.instanceList }}"]
  {{- end }}
  securityContext:
    runAsUser: 2 # non-root user
    allowPrivilegeEscalation: false
  {{- if not .Values.workloadIdentity.enabled }}
  volumeMounts:
    - name: cloudsql-instance-credentials
      mountPath: /secrets/cloudsql
      readOnly: true
  {{- end }}
  resources:
    requests:
      memory: {{ default "512Mi" .Values.cloudSqlSidecar.memory }}
      cpu: {{ default "300m" .Values.cloudSqlSidecar.cpu }}
    limits:
      memory: {{ default "512Mi" .Values.cloudSqlSidecar.memory }}
      cpu: {{ default "300m" .Values.cloudSqlSidecar.cpu }}
{{- end -}}

{{ define "cmp-helm-chart.cloudSqlSidecar.volume" }}
- name: cloudsql-instance-credentials
  secret:
    defaultMode: 420
    secretName: {{ default "cloudsql" .Values.cloudSqlSidecar.credentialsSecretName }}
{{- end -}}
