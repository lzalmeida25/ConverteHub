# Contribuindo com o ConverteHub

Este guia vale para pessoas e agentes. Consulte o [guia de agentes](AGENTS.md) para papéis, níveis de tarefa e procedimentos diante de bloqueios. Os comandos de instalação, execução e testes estão no [README](README.md). A [arquitetura](docs/ARCHITECTURE.md) descreve o comportamento atual e suas limitações.

## Fluxo da entrega

1. Defina a tarefa e obtenha a aprovação de Luiz para o objetivo, o escopo e os critérios de aceitação.
2. Prepare o repositório e crie ou reutilize a branch da tarefa.
3. Implemente dentro do escopo, execute as verificações pertinentes e revise o diff.
4. Prepare o índice e crie o commit local conforme a autorização da tarefa.
5. Após autorização, publique a branch e abra um Pull Request (PR) para `main`.
6. Faça a revisão aplicável ao nível e ao risco da tarefa. Após a aprovação final, Luiz realiza o `Squash and merge`.
7. Sincronize e confira a `main` local e o conteúdo integrado.

## Branches

Use uma branch por tarefa aprovada, criada a partir da `main` atualizada. Se a tarefa já tiver uma branch, continue nela. Subtarefas relacionadas à mesma entrega podem compartilhar a branch.

Antes de criar, trocar ou atualizar uma branch, confira a árvore de trabalho e o índice, preserve alterações existentes, identifique a referência de origem e investigue divergências. Atualize a `main` com a árvore e o índice limpos, somente por fast-forward.

Exemplos de nomes que descrevem o objetivo da branch:

- `feat/conversao-srt`
- `fix/metadados-ffprobe`
- `docs/instrucoes-de-uso`
- `test/limites-de-upload`
- `ci/testes-automatizados`
- `refactor/processamento-de-audio`

Esses nomes ilustram a convenção. A autorização de cada tarefa vem de Luiz.

## Commits e autorizações

Adote Conventional Commits no formato `tipo: descrição em português`. Use uma descrição clara, com acentos opcionais. Antes de criar o commit, confira o diff e o conteúdo preparado no índice, execute as verificações pertinentes e inclua somente as alterações autorizadas. Mantenha fora do commit credenciais, ambientes virtuais, amostras temporárias e arquivos gerados indevidamente. Registre como pendentes as verificações que ficaram por fazer.

| Autorização | Operações |
| --- | --- |
| **Padrão para tarefa aprovada** | `git status`, `git diff`, `git log`, `git show`, `git fetch`, troca segura de branch, atualização da `main` limpa por fast-forward, criação da branch da tarefa, `git add` apenas dos arquivos autorizados e commit local após validação. As restrições específicas da tarefa prevalecem. |
| **Explícita** | Push, abertura ou modificação de PR, exclusão de branch, amend e rebase. Uma autorização pode abranger push e abertura de PR em conjunto. |
| **Fora do fluxo normal** | Push direto para `main`, `git reset --hard`, `git clean -fd`, force push, descarte indevido de alterações e merge de PR por agentes. Uma operação destrutiva excepcional exige discussão separada e proteção dos dados. A integração segue o procedimento abaixo. |

## Testes e qualidade

Execute verificações proporcionais às alterações. Use o [README](README.md#executar-os-testes) para rodar a suíte do projeto.

| Alteração | Verificações |
| --- | --- |
| Documentação | Confira diff, whitespace, links, consistência e as instruções modificadas. |
| Código-fonte | Execute os testes pertinentes e todos os testes da suíte atual do ConverteHub. |
| Correção | Reproduza a falha e verifique a regressão quando viável. |
| Funcionalidade | Cubra sucesso, erros e regressões pertinentes. |
| Dependências | Confira instalação, compatibilidade e funcionamento. |

Faça verificações específicas quando a tarefa afetar interface, segurança ou concorrência. Preserve a cobertura. Não remova, ignore ou enfraqueça testes apenas para obter resultados positivos. Se um comportamento expressamente aprovado exigir alterar testes, justifique a mudança. Relate separadamente as verificações executadas, as que ficaram por fazer e as bloqueadas.

## Prontidão para revisão

A **Definition of Done** exige que a entrega atenda ao objetivo e ao escopo, tenha critérios de aceitação verificados e passe pelas verificações pertinentes. Confira a consistência entre código e documentação afetada, mantenha diff e índice dentro do escopo e resolva falhas impeditivas conhecidas. Deixe a entrega disponível para revisão com evidências, decisões e limitações registradas. Uma verificação essencial bloqueada mantém a validação incompleta.

| Estado | Significado |
| --- | --- |
| Planejada | A tarefa tem objetivo e plano definidos. |
| Em execução | O trabalho autorizado está em andamento. |
| Bloqueada | Uma condição impede o avanço de uma parte necessária da entrega. |
| Pronta para revisão | A entrega passou pelos critérios de prontidão e está disponível para avaliação. |
| Aprovada | Luiz deu a aprovação final. |
| Integrada | O PR foi incorporado à `main` no GitHub. |
| Concluída | A `main` local foi sincronizada e a conferência final foi realizada. |

## Pull Request e revisão

Toda entrega passa por PR para `main`. Na descrição, inclua objetivo, escopo, alterações, testes e resultados, limitações, pendências e decisões relevantes, com detalhe proporcional à tarefa. Confira branches de origem e destino, commits, arquivos, diff e checks disponíveis. O estado atual do projeto carece de CI configurada, conforme a [arquitetura](docs/ARCHITECTURE.md#limitações-e-dívida-técnica).

O Executor faz autorrevisão. O Júri faz a revisão independente conforme o [nível da tarefa](AGENTS.md#fluxo-adaptativo) e o risco. Examine a implementação, os critérios de aceitação, os testes e os riscos.

- **Achados.** Classifique cada achado conforme seu impacto na aprovação.
  - **Impeditivo:** precisa ser corrigido antes da aprovação.
  - **Não impeditivo:** pode ser registrado para tratamento posterior.
  - **Sugestão:** melhoria opcional, sem obrigação imediata.
- **Parecer.** Registre aprovado, aprovado com ressalvas, reprovado com correções obrigatórias ou inconclusivo por evidências insuficientes.

A aprovação final cabe a Luiz.

## Integração e sincronização

O `Squash and merge` cabe exclusivamente a Luiz. Depois da integração, confirme o estado do PR no GitHub e identifique o commit integrado. Confira a árvore e o índice locais, atualize a `main` por fast-forward e verifique o alinhamento local e remoto e o conteúdo integrado quando necessário. A regra de exclusão da branch está nas [autorizações de Git](#commits-e-autorizações).
