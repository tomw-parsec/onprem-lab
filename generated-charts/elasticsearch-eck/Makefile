REPO := elastic
REPO_URL := https://helm.elastic.co
CHART := elastic/eck-operator
CHART_PATH := eck-operator

update-version:
	@rm -rf ./$(CHART_PATH) templates charts
	@helm repo add $(REPO) $(REPO_URL) || true
	@helm repo update $(REPO)
	@VERSION=$$(helm search repo $(CHART) --versions | head -n2 | tail -n1 | awk '{print $$2}') && \
	 echo "Pulling $(CHART) version $${VERSION}" && \
	 helm pull $(CHART) --version $${VERSION} --untar && \
	 cp -r $(CHART_PATH)/* . && \
	 rm -rf $(CHART_PATH)
