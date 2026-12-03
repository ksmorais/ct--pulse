# CT Pulse — Recuperar acesso ao administrador (demonstração)

Este procedimento se aplica somente ao projeto `ct-pulse` e à conta demonstrativa
`admin@ctpulse.com`. Foi preparado para recuperar a conta administrativa compartilhada entre `ct-pulse-firestore-staging` e `ct-pulse-native-lab` antes da apresentação.

## Por que a senha nova do Render não funciona?

O script `start-firestore-demo.sh` define a senha inicial apenas no primeiro
preenchimento do estado SQL salvo em
`_ct_pulse_private/sql_snapshot_v1`. Depois disso, o login compara a
senha digitada com o hash existente **no snapshot compartilhado**.
Alterar `CT_DEMO_ADMIN_PASSWORD` no Render NÃO redefine essa conta.

Os serviços `ct-pulse-firestore-staging` e `ct-pulse-native-lab` compartilham
este snapshot. O laboratório nativo tem documentos de alunos próprios,
mas usa a sessão de administrador da base compartilhada.

**Antes de resetar:** tente a senha original com `admin@ctpulse.com`
e confirme que o login não está temporariamente bloqueado por tentativas demais.
A mensagem de 429 requer respeitar o período de espera; não desative limites.

## Recuperação segura sem excluir dados

O script `admin_demo_recovery.py` funciona **apenas no computador local**,
usando a credencial Firebase que você já configurou. Ele não adiciona
endpoint HTTP nem exige alteração do Render.

1. Abra VS Code → Terminal PowerShell, sem compartilhar senhas ou JSON.
2. Execute na nova branch (partindo de `C:\CT-mobile`):

```powershell
git fetch origin
git switch --track origin/release/ctpulse-v2-apresentacao
cd web-v2
```

Se a branch já estiver no computador, use
`git switch release/ctpulse-v2-apresentacao`.

3. Configure em seu próprio terminal as variáveis de ambiente:
   - `FIREBASE_PROJECT_ID=ct-pulse`
   - `GOOGLE_APPLICATION_CREDENTIALS`: caminho local COMPLETO da credencial
     armazenada fora da pasta do Git. Não envie a chave para chats ou commits.
   - Verifique o caminho sem imprimir o conteúdo do JSON com:
     `Test-Path $env:GOOGLE_APPLICATION_CREDENTIALS` (esperado: `True`).

4. Para apenas conferir se a conta existe e está ativa, execute:

```powershell
python admin_demo_recovery.py status
```

5. **Só se a senha original não funcionar**, execute:

```powershell
python admin_demo_recovery.py reset
```

Confirme digitando `REDEFINIR`, depois informe uma **senha nova e exclusiva**
de 12 a 128 caracteres e repita-a. A digitação é ocultada; não coloque a senha
na linha de comando, nos prints ou nas variáveis visíveis do Render.

O script altera exclusivamente o hash de senha da conta
`admin@ctpulse.com` e encerra as sessões anteriores **dessa conta**.
Alunos, professores, turmas, avisos, registros financeiros e dados do
laboratório nativo não são excluídos. A atualização ocorre em uma
transação Firestore e não substitui alterações concorrentes sem verificação.

6. Abra novamente:
   - https://ct-pulse-native-lab.onrender.com
   - E-mail: `admin@ctpulse.com`
   - Senha: a nova senha definida localmente

Se aparecer erro de muitas tentativas, aguarde o desbloqueio antes de tentar novamente.

## Limites e cuidados

- Esse procedimento redefine a conta demonstrativa no snapshot **compartilhado**
  com o staging; ela passará a usar a mesma senha nova nos dois serviços.
- A variável `CT_DEMO_ADMIN_PASSWORD` do Render pode continuar com um valor
  diferente, pois só será usada em uma inicialização de banco vazio. Para evitar
  confusão, documente o novo processo de recuperação internamente, sem publicar senhas.
- Não edite os campos do Firestore manualmente nem execute `server.py demo` no
  serviço já implantado. Não exclua `sql_snapshot_v1`.
- Se for erro **503**, a causa pode ser comunicação com Firestore, não senha;
  verifique os logs do Render sem compartilhar credenciais.
- Se o `status` indicar conta inativa ou inexistente, **não** force alterações
  sem diagnóstico. O script para com segurança.
- Este mecanismo é excepcional para **ambiente acadêmico com dados fictícios**.
  Antes de atender usuários reais, migre para autenticação gerenciada e fluxo
  de recuperação com verificação de identidade.
