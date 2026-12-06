# Bling Fiscal Compliance & NCM Auditor (BLING)

Automatiza a auditoria preventiva de tributação cruzando o NCM do produto com a tabela IBPT vigente, bloqueando a emissão de NF-e com CFOP ou alíquota de ICMS/PIS/COFINS incorretos para evitar multas fiscais.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/bling/bling-fiscal-compliance-ncm-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/bling/bling-fiscal-compliance-ncm-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/bling/bling-fiscal-compliance-ncm-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/bling-fiscal-compliance-ncm-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
