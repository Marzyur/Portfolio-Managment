# QUANTICA - DEPLOYMENT PLAN & EXECUTION GUIDE
**Version**: 1.0 | **Date**: April 28, 2026 | **Status**: READY FOR DEPLOYMENT

---

## 📋 TABLE OF CONTENTS
1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Azure Infrastructure Setup](#azure-infrastructure-setup)
3. [Application Deployment](#application-deployment)
4. [Post-Deployment Validation](#post-deployment-validation)
5. [Monitoring & Operations](#monitoring--operations)
6. [Rollback Procedures](#rollback-procedures)

---

## ✅ PRE-DEPLOYMENT CHECKLIST

### Environmental Setup
- [x] Azure Subscription: `Sandbox AI DS - 1003867` (0bf1e080-6f8c-4569-9e8e-2a1fc5f1caaa)
- [x] Resource Group: `ODL-GHAZ-2177794` (East US)
- [x] Azure CLI authenticated (User: odl_user_2177794@sandboxailabs1010.onmicrosoft.com)
- [x] Python 3.11.9 environment: `quantica`
- [x] Git repository initialized (`.gitignore` configured)

### Core Services Provisioned
- [x] **Azure OpenAI** - GPT-4o model deployed
  - Service: `Azure-openaiservice-2211`
  - Endpoint: `https://azure-openaiservice-2211.openai.azure.com/`
  - Deployment: `gpt-4o`
  
- [x] **Azure SQL Server** - `quantica-sql-9308`
  - Endpoint: `quantica-sql-9308.database.windows.net`
  - Database: `quantica_audit`
  - Admin: `sqladmin`
  
- [x] **Python Dependencies**
  - pandas, numpy, yfinance, requests
  - streamlit (dashboard)
  - openai (Azure OpenAI SDK)
  - pyodbc (SQL Server driver)
  - python-dotenv (environment configuration)

### Configuration Files
- [x] `.env` - Azure OpenAI + SQL credentials configured
- [x] `.env.example` - Template for environment variables
- [x] `.gitignore` - Prevents credential leakage
- [x] `requirements.txt` - All Python dependencies listed
- [x] `config.py` - Application configuration

---

## 🏗️ AZURE INFRASTRUCTURE SETUP

### Phase 1: Container Registry (for Docker images)
```bash
# Create Azure Container Registry
az acr create --resource-group ODL-GHAZ-2177794 \
  --name quanticaacr9308 \
  --sku Standard

# Expected output:
# - Registry: quanticaacr9308.azurecr.io
# - Admin user enabled
# - Status: Active
```

### Phase 2: Container Apps Environment
```bash
# Create Container Apps environment
az containerapp env create \
  --name quantica-env \
  --resource-group ODL-GHAZ-2177794 \
  --location eastus

# Expected output:
# - Environment ID created
# - Default domain: *.scm.eastus.azurecontainerapps.io
```

### Phase 3: Deploy Container App
```bash
# Build and push Docker image
docker build -t quanticaacr9308.azurecr.io/quantica:1.0 .
az acr login --name quanticaacr9308
docker push quanticaacr9308.azurecr.io/quantica:1.0

# Deploy to Container Apps
az containerapp create \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794 \
  --environment quantica-env \
  --image quanticaacr9308.azurecr.io/quantica:1.0 \
  --target-port 8501 \
  --ingress external \
  --query properties.configuration.ingress.fqdn

# Expected output:
# - Container App URL (e.g., quantica-app.scm.eastus.azurecontainerapps.io)
# - Status: Active
```

### Phase 4: Configure Secrets (Azure Key Vault)
```bash
# Create Key Vault
az keyvault create --resource-group ODL-GHAZ-2177794 \
  --name quantica-kv-9308 \
  --location eastus

# Store secrets
az keyvault secret set --vault-name quantica-kv-9308 \
  --name AzureOpenAIKey \
  --value <AZURE_OPENAI_KEY>

az keyvault secret set --vault-name quantica-kv-9308 \
  --name SqlPassword \
  --value "Quantica@2026!Pass"

# Grant Container App access to Key Vault
az keyvault set-policy --name quantica-kv-9308 \
  --object-id <CONTAINER_APP_IDENTITY> \
  --secret-permissions get list
```

---

## 📦 APPLICATION DEPLOYMENT

### Option A: Docker Container Deployment (Recommended)

**Step 1: Build Docker Image**
```bash
docker build -t quantica:1.0 \
  --build-arg PYTHON_VERSION=3.11 \
  -f Dockerfile .

# Verify build
docker image ls | grep quantica
```

**Step 2: Test Locally**
```bash
docker run -p 8501:8501 \
  -e AZURE_OPENAI_ENDPOINT=<endpoint> \
  -e AZURE_OPENAI_KEY=<key> \
  -e SQL_SERVER=quantica-sql-9308.database.windows.net \
  quantica:1.0

# Dashboard should be available at http://localhost:8501
```

**Step 3: Push to Azure Container Registry**
```bash
docker tag quantica:1.0 quanticaacr9308.azurecr.io/quantica:1.0
az acr login --name quanticaacr9308
docker push quanticaacr9308.azurecr.io/quantica:1.0
```

**Step 4: Deploy to Azure Container Apps**
(See Phase 3 above)

---

### Option B: Direct Python Deployment (Development)

**Step 1: Clone Repository**
```bash
git clone https://github.com/yourorg/quantica.git
cd quantica
```

**Step 2: Set Up Python Environment**
```bash
python -m venv quantica_env
quantica_env\Scripts\activate
pip install -r requirements.txt
```

**Step 3: Configure Environment**
```bash
cp .env.example .env
# Edit .env with Azure credentials
```

**Step 4: Initialize Database**
```bash
# Create SQL tables (run audit_schema.sql)
sqlcmd -S quantica-sql-9308.database.windows.net \
  -U sqladmin -P "Quantica@2026!Pass" \
  -d quantica_audit \
  -i src/database/audit_schema.sql
```

**Step 5: Run CLI Pipeline**
```bash
python main.py
# Output: Portfolio analysis with LLM insights
```

**Step 6: Launch Dashboard**
```bash
streamlit run src/dashboard/dashboard.py
# Dashboard available at http://localhost:8501
```

---

## 🔍 POST-DEPLOYMENT VALIDATION

### Health Checks

**1. Azure Services Verification**
```bash
# Check OpenAI Service
az cognitiveservices account show \
  --resource-group ODL-GHAZ-2177794 \
  --name Azure-openaiservice-2211 \
  --query "properties.endpoint"

# Check SQL Server
az sql server show \
  --resource-group ODL-GHAZ-2177794 \
  --name quantica-sql-9308

# Check Container App (if deployed)
az containerapp show \
  --resource-group ODL-GHAZ-2177794 \
  --name quantica-app
```

**2. Application Connectivity Test**
```python
# Test Azure OpenAI
from openai import AzureOpenAI
client = AzureOpenAI(
  api_key=os.getenv("AZURE_OPENAI_KEY"),
  api_version="2024-02-15-preview",
  azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)
response = client.chat.completions.create(
  model="gpt-4o",
  messages=[{"role": "user", "content": "Hello"}]
)
print("✓ OpenAI connection OK")

# Test SQL Database
import pyodbc
conn = pyodbc.connect(...)
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM portfolio_breaches")
print(f"✓ SQL connection OK - {cursor.fetchone()[0]} breaches logged")
```

**3. Dashboard Accessibility**
- Navigate to dashboard URL
- Verify all 4 tabs load (Portfolio Overview, Breach Alerts, Rebalancing Scenarios, Audit Trail)
- Test data refresh
- Verify LLM insights display

**4. RM Approval Workflow**
- Test Approve/Reject/Request Modifications buttons
- Verify RM name requirement
- Confirm decisions logged to SQL
- Query audit trail in database

---

## 📊 MONITORING & OPERATIONS

### 1. Application Monitoring
```bash
# Azure Monitor setup
az monitor metrics-definitions list \
  --resource /subscriptions/0bf1e080-6f8c-4569-9e8e-2a1fc5f1caaa/resourceGroups/ODL-GHAZ-2177794/providers/Microsoft.App/containerApps/quantica-app

# Create alerts
az monitor metrics alert create \
  --resource-group ODL-GHAZ-2177794 \
  --name quantica-cpu-alert \
  --description "Alert when CPU > 80%" \
  --scopes /subscriptions/.../resourceGroups/.../providers/.../quantica-app \
  --condition "avg Percentage CPU > 80"
```

### 2. Log Aggregation
```bash
# Stream logs from Container App
az containerapp logs show \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794 \
  --follow

# View historical logs in Azure Monitor
# Search: "quantica-app" in Azure Log Analytics
```

### 3. Database Monitoring
```sql
-- Monitor SQL query performance
SELECT TOP 10 * FROM sys.dm_exec_query_stats 
ORDER BY total_worker_time DESC

-- Monitor table sizes
SELECT 
  OBJECT_NAME(i.object_id) AS TableName,
  SUM(s.row_count) AS Rows
FROM sys.dm_db_partition_stats s
JOIN sys.indexes i ON s.object_id = i.object_id
GROUP BY i.object_id
ORDER BY SUM(s.row_count) DESC
```

### 4. Scheduled Tasks
```bash
# Daily breach detection (via Azure Logic Apps)
# Schedule: 9:00 AM EST daily
# Action: Execute "python main.py" on compute
# Output: Log results to SQL, email breaches to RMs

# Weekly compliance reports
# Schedule: Monday 8:00 AM EST
# Query: SELECT approval count, rejection rate, avg response time
# Action: Email report to compliance team
```

---

## 🔄 ROLLBACK PROCEDURES

### Scenario 1: Container App Deployment Failed

```bash
# Revert to previous image version
az containerapp update \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794 \
  --image quanticaacr9308.azurecr.io/quantica:0.9

# Or rollback to previous Container App revision
az containerapp revision list \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794

az containerapp revision activate \
  --name quantica-app \
  --revision quantica-app--<previous-revision> \
  --resource-group ODL-GHAZ-2177794
```

### Scenario 2: Database Corruption

```bash
# List available backups
az sql db list-restores \
  --resource-group ODL-GHAZ-2177794 \
  --server quantica-sql-9308 \
  --name quantica_audit

# Restore to point-in-time
az sql db restore \
  --resource-group ODL-GHAZ-2177794 \
  --server quantica-sql-9308 \
  --name quantica_audit_restored \
  --from-name quantica_audit \
  --restore-point-in-time 2026-04-28T10:00:00
```

### Scenario 3: Azure OpenAI Service Unavailable

```bash
# Switch to fallback LLM service (if available)
# Update .env: AZURE_OPENAI_ENDPOINT=<fallback-endpoint>

# Or disable LLM features temporarily
# Fallback: Return simple text explanations without AI
# File: src/agents/llm_commentary_agent.py
# Set: self.enabled = False
```

---

## 📈 SCALING CONSIDERATIONS

### Horizontal Scaling (Multiple Instances)
```bash
# Scale Container App to 3 replicas
az containerapp update \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794 \
  --min-replicas 3 \
  --max-replicas 10

# Enable autoscaling based on CPU
az containerapp create-or-update \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794 \
  --enable-dapr false \
  --scale-rule-name cpu-rule \
  --scale-rule-type cpu \
  --scale-rule-threshold 70
```

### Database Scaling
```bash
# Upgrade SQL database tier
az sql db update \
  --resource-group ODL-GHAZ-2177794 \
  --server quantica-sql-9308 \
  --name quantica_audit \
  --edition "Premium" \
  --capacity 125
```

---

## 📞 SUPPORT & TROUBLESHOOTING

### Common Issues

**1. "DeploymentNotFound" for GPT-4o**
```
Error: The API deployment for this resource does not exist
Fix: Verify deployment name matches: az cognitiveservices account deployment list
```

**2. "Connection timeout" to SQL Server**
```
Error: Timeout expired. The timeout period elapsed...
Fix: Check firewall rules:
az sql server firewall-rule list --resource-group ODL-GHAZ-2177794 --server quantica-sql-9308
```

**3. "Module not found" errors**
```
Error: ModuleNotFoundError: No module named 'openai'
Fix: Reinstall requirements:
pip install -r requirements.txt --upgrade
```

### Debug Commands
```bash
# Check environment variables
env | grep -i azure

# Test OpenAI connectivity
python -c "from openai import AzureOpenAI; print('✓ OpenAI library OK')"

# Test SQL connectivity
python -c "import pyodbc; print('✓ pyodbc library OK')"

# View full logs
docker logs quantica-app

# SSH into container
az containerapp exec -n quantica-app -r <revision>
```

---

## ✅ DEPLOYMENT SIGN-OFF

- [ ] Pre-deployment checklist completed
- [ ] Azure infrastructure provisioned
- [ ] Application deployed (Docker or Python)
- [ ] All post-deployment validations passed
- [ ] Monitoring configured
- [ ] Team trained on operations
- [ ] Rollback procedures documented

**Deployment Date**: _______________
**Deployed By**: _______________
**Approved By**: _______________

---

## 📎 APPENDIX: USEFUL COMMANDS

```bash
# Quick deployment summary
az resource list --resource-group ODL-GHAZ-2177794 --query "[].{name:name, type:type}"

# Cost analysis
az consumption budgets list --resource-group ODL-GHAZ-2177794

# Connect to container
az containerapp exec \
  --name quantica-app \
  --resource-group ODL-GHAZ-2177794

# View real-time dashboard
streamlit run src/dashboard/dashboard.py
```

---

**Last Updated**: April 28, 2026 | **Next Review**: May 28, 2026
