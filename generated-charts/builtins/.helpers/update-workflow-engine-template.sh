#!/usr/bin/env bash

# This script is used to update a built-in template in the workflow engine.

set -euo pipefail

# Uncomment the following line to enable debug mode:
# set -x

for workflow_engine_template in $TEMPLATES_DIRECTORY/*
do
  filename=$(basename -- "${workflow_engine_template}")
  template_name="${filename%.*}"
  echo "template_name: $template_name"
  patchResponse=$(curl -s -w "%{http_code}" -X 'PATCH' \
      "${WORKFLOW_ENGINE_URL}/workflow-engine/v1/organizations/1/built-in/${template_name}?force=true" \
      -H 'accept: application/json' \
      -H 'Content-Type: application/x-yaml' \
      -H 'X-Original-Host: workflow-engine.digital-twins' \
      -H 'X-User: {"genesisId": "5772465996530", "uuid": "cf5e08f4-64f9-4f63-96eb-66a2d1206fe1", "adsId": "59aea426064ab40028f94804", "resourceRoles": {"organization:5773165602028": ["owner"]}, "roles": ["ads-publisher-admin"], "genesisToken": "FYkztMZzyxuINe1cMDkdcBiLnpgMFbY4X6kyTKRxetM005f001fD", "sessionId": "a4680a5d377407411c6d7d7c6db42cd4a9be4ddf6911e50f15898202411fb4aa"}' \
      -d "$(cat ${workflow_engine_template})")

  patchResponseCode=$(echo "$patchResponse" | tail -c 4)

  if [ "$patchResponseCode" -eq 404 ]; then
      echo "Template not found. Creating..."
      createResponse=$(curl -s -w "%{http_code}" -X 'POST' \
        "${WORKFLOW_ENGINE_URL}/workflow-engine/v1/organizations/1/built-in?force=true" \
        -H 'accept: application/json' \
        -H 'Content-Type: application/x-yaml' \
        -H 'X-Original-Host: workflow-engine.digital-twins' \
        -H 'X-User: {"genesisId": "5772465996530", "uuid": "cf5e08f4-64f9-4f63-96eb-66a2d1206fe1", "adsId": "59aea426064ab40028f94804", "resourceRoles": {"organization:5773165602028": ["owner"]}, "roles": ["ads-publisher-admin"], "genesisToken": "FYkztMZzyxuINe1cMDkdcBiLnpgMFbY4X6kyTKRxetM005f001fD", "sessionId": "a4680a5d377407411c6d7d7c6db42cd4a9be4ddf6911e50f15898202411fb4aa"}' \
        -d "$(cat ${workflow_engine_template})")
      createResponseCode=$(echo "$createResponse" | tail -c 4)
      if [ "$createResponseCode" -ne 201 ]; then
        echo "ERROR: Failed to create template with error: $createResponse"
        exit 1
      else
        echo "Successfully created the template."
      fi
  elif [ "$patchResponseCode" -eq 200 ]; then
    echo "Successfully patched the template: $patchResponse"
  else
    echo "ERROR: Something went wrong when patching the template: $patchResponse"
    exit 1
  fi
done