# Digital Clock

Relógio digital para desktop em Python + Tkinter: relógio 12/24h, alarmes,
cronômetro, temporizador, calendário e personalização de aparência.

## Instalação (Windows)

1. Instale o Python 3.9 ou superior em <https://www.python.org/downloads/>.
   Marque **Add python.exe to PATH** e mantenha a opção **tcl/tk and IDLE**.
2. Extraia o .zip e abra o *Prompt de Comando* dentro da pasta `digital_clock`.
3. (Opcional) Instale o pygame-ce:

       py -m pip install -r requirements.txt

   Se a instalação falhar, pode ignorar: o som usa o recurso nativo do Windows.

## Execução

    py main.py

## Como usar

| Tela | O que fazer |
|------|-------------|
| Relógio | Botão **Alternar 12h / 24h** e atalhos para as demais telas. |
| Alarme | Escolha hora e minuto, descreva e clique em **Adicionar**. Ative, desative ou exclua na lista. Quando tocar, use **Parar alarme** (ou Esc). |
| Cronômetro | Iniciar, Pausar, Continuar e Zerar. |
| Temporizador | Defina horas, minutos e segundos. Iniciar (também retoma após pausa), Pausar e Reiniciar (volta ao tempo definido). |
| Calendário | **◀ ▶** mudam o mês; **Hoje** volta ao mês atual. |
| Personalizar | Tema claro/escuro, cor dos números, fundo e tamanho da fonte do relógio. |

**Importante:** alarmes e temporizador só tocam com o programa aberto (pode estar
minimizado) e o computador ligado, fora do modo de suspensão. Se o programa estava
fechado no horário, o alarme fica para a próxima ocorrência.

Alarmes e preferências ficam em `%APPDATA%\DigitalClock`.

## Estrutura

| Arquivo | Responsabilidade |
|---------|------------------|
| `main.py` | Janela, menu, laço de atualização e notificações |
| `clock.py` | Formatação de data/hora e tela principal |
| `alarm.py` | Regras, armazenamento e tela de alarmes |
| `stopwatch.py` | Cronômetro |
| `timer.py` | Temporizador |
| `calendar_view.py` | Calendário |
| `settings.py` | Preferências, temas e tela de personalização |
| `ui.py` | Componentes visuais reutilizáveis |
| `sound.py` | Geração e reprodução do som de alarme |

### Decisões de projeto

- **`calendar_view.py` em vez de `calendar.py`:** um arquivo `calendar.py` encobriria
  o módulo padrão `calendar` do Python e causaria erros de importação.
- **Sem `threading`:** o laço `after()` do Tkinter atualiza a tela e o som toca de
  forma assíncrona. Isso evita acessar o Tkinter a partir de outras threads.
- **Precisão:** cronômetro e temporizador calculam a diferença em um relógio
  monotônico, então atrasos da interface não se acumulam.
