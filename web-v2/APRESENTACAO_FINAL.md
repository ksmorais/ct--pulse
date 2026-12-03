# CT Pulse V2 — versão de apresentação acadêmica

**Situação:** release candidate (versão candidata, não publicada automaticamente no Render).  
**Branch:** `release/ctpulse-v2-apresentacao`  
**Repositório:** https://github.com/ksmorais/ct--pulse

## 1. O que apresentar

CT Pulse V2 é uma aplicação web responsiva para organizar a rotina de um centro de treinamento de **Muay Thai e Jiu-Jitsu**, oferecendo visões distintas para administração, professores e alunos.

### Recursos demonstráveis nesta versão

| Administração | Professores | Alunos |
|---|---|---|
| Visão geral e indicadores | Consultar turmas | Consultar turmas |
| Cadastrar/editar/desativar alunos | Registrar chamadas | Inscrever-se nas turmas |
| Gerenciar professores | Registrar graduação | Agendar e cancelar aulas |
| Criar/editar turmas e inscrições | Publicar e editar avisos próprios | Consultar evolução |
| Gerar/acompanhar mensalidades | Consultar avisos | Consultar mensalidades simuladas |
| Criar/editar/excluir comunicados | Alterar senha | Ler comunicados e alterar senha |

Os dados da aplicação de apresentação são persistidos no **Cloud Firestore** por meio de uma **ponte SQL demonstrativa** (snapshot comprimido). A versão definitiva de coleções nativas separadas ainda está em desenvolvimento nas branches experimentais; **não afirmar que toda a API já é 100% nativa Firestore**.

Pix, boleto e cartão são **simulações de seleção de método**. Não há emissão nem processamento de pagamento real.

## 2. Preparação técnica — antes da apresentação

### Escolher UMA URL para demonstrar

Usar preferencialmente o serviço já existente `ct-pulse-firestore-staging` no Render. Não usar o `ct-pulse-native-lab` para apresentar um sistema consolidado: aquele serviço é um laboratório separado, com inscrições sem login e sem integração completa.

**Não apagar** o serviço, o banco ou documentos do Firebase. Não fechar branches/PRs automaticamente.

Configuração prevista no serviço que você escolher para a apresentação:

| Campo Render | Valor |
|---|---|
| Branch | `release/ctpulse-v2-apresentacao` |
| Root Directory | `web-v2` |
| Language | Python |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `bash start-presentation.sh` |
| Compute | Free |

Variáveis obrigatórias:
- `FIREBASE_PROJECT_ID=ct-pulse`.
- `FIREBASE_SERVICE_ACCOUNT_JSON` (segredo de conta de serviço, **nunca inserir no GitHub**).
- `CT_SECURE_COOKIE=1` para HTTPS.
- `CT_ALLOW_SIGNUP=0` por padrão. Para demonstrar inscrição pública de novos alunos fictícios, ative `CT_ALLOW_SIGNUP=1` só pelo tempo necessário e desative depois.

O script `start-presentation.sh` define:
- `CT_PERSISTENCE=firestore`.
- `CT_FIRESTORE_DEMO_SEED=0`, **impedindo criação automática de um banco vazio**.
- `CT_PAYMENT_DEMO=1`, mantendo métodos financeiros simulados.
- pré-checagem somente leitura da conta admin e dados existentes.

O startup faz leitura de segurança antes de iniciar o Gunicorn. Se o banco remoto for inacessível, o serviço falhará com segurança em vez de exibir uma base vazia.

**Atenção:** como o snapshot é compartilhado entre `ct-pulse-firestore-staging` e `ct-pulse-native-lab`, cadastros e senhas alterados na base original podem ser percebidos em ambos. Não execute `server.py demo` nem delete `_ct_pulse_private/sql_snapshot_v1`.

### Teste local (sem criar/editar documentos)

No terminal PowerShell do VS Code:

```powershell
cd C:\CT-mobile
git fetch origin
git switch --track origin/release/ctpulse-v2-apresentacao
cd web-v2
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python presentation_preflight.py
```

Se a branch já existir localmente, use `git switch release/ctpulse-v2-apresentacao`. `presentation_preflight.py` usa `FIREBASE_PROJECT_ID` e a credencial local já configurada em `GOOGLE_APPLICATION_CREDENTIALS`. O teste apresenta **apenas contagens**, sem imprimir nomes/e-mails/senhas. Não há escrita remota.

**Login administrador:** `admin@ctpulse.com`. A senha está armazenada como hash no banco, não nas variáveis atuais do Render. Se não souber a senha antiga, consulte `ADMIN_LOGIN_RECOVERY.md` e use `admin_demo_recovery.py status` e, se necessário, o `reset` local. O reset não foi executado automaticamente.

### Checagem de aceite da interface

- [ ] Login do administrador com senha conhecida.
- [ ] Abrir Início e confirmar indicadores.
- [ ] Abrir Alunos, Professores e Turmas.
- [ ] Abrir Financeiro e confirmar aviso de **pagamentos simulados**.
- [ ] Criar, editar e excluir apenas um aviso **fictício**.
- [ ] Login de professor: acessar Chamada e Graduação.
- [ ] Login de aluno: consultar Turmas, reserva e mensalidade demonstrativa.
- [ ] Abrir no celular e verificar navegação, botões e texto.
- [ ] Atualizar a página e confirmar os dados (Firestore).
- [ ] Checar logs do Render, sem erros 500/503 e **sem expor segredos**.

Caso prefira não modificar a base ao vivo, use os registros demonstrativos existentes. As rotinas de criação/desativação devem ser descritas, mas não precisam ser executadas perante o público.

## 3. Roteiro sugerido de demonstração (8–10 minutos)

**0:00–1:00 — Contexto.** Explique o problema: centralizar cadastros, aulas, presença, comunicados e mensalidades de um CT de artes marciais, evitando controles fragmentados.

**1:00–2:00 — Arquitetura.** Mostre a aplicação responsiva. Backend Python; Render hospeda a API; Firestore guarda o estado demonstrativo para sobreviver a reinícios. Cite honestamente que a migração para documentos nativos por domínio está em evolução.

**2:00–4:30 — Administrador.** Inicie sessão no perfil administrativo; exiba painel, alunos e professores; mostre a gestão de turmas e a capacidade de inscrições.

**4:30–6:00 — Operação da academia.** Mostre avisos e gestão de chamada; se necessário use o perfil professor para registrar presença e evolução de graduação.

**6:00–7:30 — Experiência do aluno.** Abra o perfil de aluno, consulte grade, opções de inscrição/agendamento e histórico de mensalidades. Reforce que os métodos de pagamento são simulados.

**7:30–8:30 — Persistência e responsividade.** Recarregue uma página, explique que os dados persistem no Firebase e mostre uma tela menor/celular.

**8:30–10:00 — Conclusões e próximos passos.** Destaque o MVP integrado e funcional para demonstração, os testes automatizados, limitações acadêmicas, e evolução planejada para autenticação gerenciada, Firestore por entidades, notificações e pagamentos reais.

## 4. Contingências

- **Render Free dormiu:** a primeira requisição pode demorar aproximadamente um minuto após inatividade. Abra a URL com antecedência e mantenha uma janela ativa durante a demonstração. Não faça requisições automatizadas artificiais de keep-alive.
- **401 antes de login:** normal na consulta `/api/state`.
- **401 no login:** e-mail/senha incorretos (ou cookie expirado); use o procedimento de recuperação, sem apagar o banco.
- **429:** respeitar o período de bloqueio por tentativas inválidas.
- **503:** revisar conexão Firebase/variáveis no Render; não tentar recriar a base.
- **Não mostrar:** JSON de credenciais, senhas, environment variables, CPF, dados bancários, hashes ou chaves privadas em screenshots.
- **Plano B:** deixe screenshots previamente capturadas do painel, turmas, financeiro simulado e perfil do aluno, sem dados reais. O plano B não substitui os testes de funcionamento.

## 5. Critérios de entrega

Esta release candidate é adequada à **apresentação de um protótipo web demonstrativo** se os itens da checagem de aceite passarem após o deploy. Não é pronta para operar uma academia com dados reais: faltam autenticação gerenciada, separação de coleções, backups/recovery, controles LGPD, testes de carga e integração confiável de meios de pagamento e aplicativo nativo.

**Não mesclar automaticamente PRs #4–#8 ao fluxo da demonstração.** O código experimental permanece disponível para evolução posterior, sem necessidade de abrir mais serviços Render.
