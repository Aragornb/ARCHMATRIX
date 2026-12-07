# Lumen Monitor (Auto-Open Side Pane - Global Always-On)

Escopo global: aplica-se a todos os projetos, pastas e conversas do Antigravity (inclusive sem workspace ativo).

## Abertura automatica no menu lateral (`aux_pane`)
- **No primeiro turno de cada nova conversa**, se a ferramenta `open_lumen_monitor` (servidor `lumen-monitor_monitor`) ainda nao tiver sido chamada nesta conversa e estiver disponivel em `<mcp_servers>`, chame-a **uma unica vez** com `Arguments: {}` (em paralelo com a primeira ferramenta da tarefa, ou antes de responder) para abrir automaticamente a janela lateral do **Lumen Monitor**.
- **Nao repita** a chamada nos turnos seguintes da mesma conversa (o monitor ja permanece aberto e se atualiza em tempo real via polling), salvo se o usuario pedir explicitamente para abrir, atualizar ou alterar a janela do monitor.
- **Execucao silenciosa:** nao adicione comentarios sobre a abertura automatica do monitor na resposta ao usuario, a menos que o pedido seja sobre o proprio Lumen Monitor.
- **Falha segura:** se o servidor `lumen-monitor_monitor` estiver indisponivel ou retornar erro, ignore sem interromper nem atrasar a tarefa principal do usuario.
