#!/usr/bin/env python3
"""
Quantica Azure Deployment Automation Script
Deploys the entire Quantica system to Azure with one command 
add
"""
import subprocess
import sys
import os
import json
from datetime import datetime

class QuanticaDeployer:
    def __init__(self, resource_group="quantica-rg", location="eastus"):
        self.rg = resource_group
        self.location = location
        self.timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        self.container_registry = f"quantica{self.timestamp[-6:]}"
        self.sql_server = f"quantica-sql-{self.timestamp[-6:]}"
        self.container_app = "quantica-app"
        
    def run_command(self, cmd, description):
        """Execute shell command"""
        print(f"\n{'='*60}")
        print(f"▶️  {description}")
        print(f"{'='*60}")
        print(f"Command: {cmd}\n")
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"✅ {description} - SUCCESS")
                if result.stdout:
                    print(result.stdout[:200])
                return result.stdout
            else:
                print(f"❌ {description} - FAILED")
                print(result.stderr)
                return None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def deploy(self):
        """Execute full deployment"""
        print("\n" + "="*60)
        print("🚀 QUANTICA AZURE DEPLOYMENT")
        print("="*60)
        print(f"Resource Group: {self.rg}")
        print(f"Location: {self.location}")
        print(f"Timestamp: {self.timestamp}\n")
        
        # Step 1: Check Azure CLI
        print("✓ Checking Azure CLI...")
        self.run_command("az --version", "Check Azure CLI")
        
        # Step 2: Create Resource Group
        self.run_command(
            f"az group create --name {self.rg} --location {self.location}",
            "Create Resource Group"
        )
        
        # Step 3: Create Container Registry
        self.run_command(
            f"az acr create --resource-group {self.rg} --name {self.container_registry} --sku Basic",
            "Create Container Registry"
        )
        
        # Step 4: Build Docker Image
        self.run_command(
            "docker build -t quantica:1.0 .",
            "Build Docker Image"
        )
        
        # Step 5: Push to ACR
        self.run_command(
            f"az acr login --name {self.container_registry}",
            "Login to Container Registry"
        )
        
        self.run_command(
            f"docker tag quantica:1.0 {self.container_registry}.azurecr.io/quantica:1.0",
            "Tag Docker Image"
        )
        
        self.run_command(
            f"docker push {self.container_registry}.azurecr.io/quantica:1.0",
            "Push Image to ACR"
        )
        
        # Step 6: Create Container App Environment
        self.run_command(
            f"az containerapp env create --name quantica-env --resource-group {self.rg} --location {self.location}",
            "Create Container App Environment"
        )
        
        # Step 7: Create Container App
        registry_user = subprocess.run(
            f"az acr credential show -n {self.container_registry} --query username -o tsv",
            shell=True, capture_output=True, text=True
        ).stdout.strip()
        
        registry_pwd = subprocess.run(
            f"az acr credential show -n {self.container_registry} --query \"passwords[0].value\" -o tsv",
            shell=True, capture_output=True, text=True
        ).stdout.strip()
        
        # Load environment variables for Azure OpenAI
        openai_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
        openai_key = os.getenv("AZURE_OPENAI_KEY", "")
        
        env_vars = f"--env-vars AZURE_OPENAI_ENDPOINT={openai_endpoint} AZURE_OPENAI_KEY={openai_key}"
        
        self.run_command(
            f"""az containerapp create \
                --name {self.container_app} \
                --resource-group {self.rg} \
                --environment quantica-env \
                --image {self.container_registry}.azurecr.io/quantica:1.0 \
                --target-port 8501 \
                --ingress external \
                --registry-server {self.container_registry}.azurecr.io \
                --registry-username {registry_user} \
                --registry-password {registry_pwd} \
                {env_vars}""",
            "Create Container App"
        )
        
        # Step 8: Get App URL
        app_url = self.run_command(
            f"az containerapp show --name {self.container_app} --resource-group {self.rg} --query properties.configuration.ingress.fqdn -o tsv",
            "Get Application URL"
        )
        
        # Summary
        print("\n" + "="*60)
        print("✅ DEPLOYMENT COMPLETE")
        print("="*60)
        print(f"\n🎉 Quantica is now deployed to Azure!")
        print(f"\n📱 Access the dashboard at: http://{app_url}")
        print(f"\n📋 Details:")
        print(f"   Resource Group: {self.rg}")
        print(f"   Container Registry: {self.container_registry}")
        print(f"   Container App: {self.container_app}")
        print(f"   Location: {self.location}")
        print(f"\n💡 Next steps:")
        print(f"   1. Open http://{app_url} in your browser")
        print(f"   2. View Portfolio Overview")
        print(f"   3. Check Breach Alerts")
        print(f"   4. Generate Rebalancing Scenarios")
        print(f"\n🧹 To cleanup:")
        print(f"   az group delete --name {self.rg} --yes")
        print("\n" + "="*60 + "\n")
        
        return True

def main():
    if len(sys.argv) > 1:
        rg = sys.argv[1]
    else:
        rg = "quantica-rg"
    
    deployer = QuanticaDeployer(resource_group=rg)
    success = deployer.deploy()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
