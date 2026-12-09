
#!/usr/bin/env python3

from std_msgs.msg import String

from lisa_pkg.modos.modo_base import ModoBaseNode

import rclpy
import time

'''
Modo Menu

Controla o comportamento da LISA enquanto está no MENU.

Responsabilidades:
- Receber comandos reconhecidos pelo detector de voz.
- Controlar a ativação por wake word.
- Solicitar mudanças de estado.
- Controlar o tempo de inatividade.
- Gerenciar as animações do MENU.

    Tópico inscrito: /visao/comando_voz
        - Tipo da mensagem: std_msgs/msg/String

'''

class ModoMenuNode(ModoBaseNode):

    def __init__(self):
        super().__init__("menu")

        # CONTROLE DE ESTADO
        self.estado_anterior = None
        self.retornando_da_soneca = False
        self.acordado = False
        self.last_command = time.monotonic()
        self.inactivity_timeout = 5 * 60
        self.entrando_em_soneca = False
        # TÓPICO DE COMANDOS DE VOZ
        self.comando_voz_subscription_ = self.create_subscription(String,"/visao/comando_voz",self.comando_voz_callback,10)
        # TIMER DE INATIVIDADE
        self.inactivity_timer_ = self.create_timer(1.0,self.verificar_inatividade)


    # ATIVAÇÃO DO MENU
    def on_ativar(self):
        self.get_logger().info("MENU iniciado.")
        self.entrando_em_soneca = False
        self.last_command = time.monotonic()
        # Se acabou de voltar da SONECA, já está acordada.
        # Não reproduz blink, pois isso não acontece atualmente.
        if self.retornando_da_soneca:
            self.retornando_da_soneca = False
            self.acordado = True
            return
        # Ao iniciar normalmente, exige wake word.
        self.acordado = False
        # Animação de entrada no MENU.
        self.gerenciador_gif.solicitar_gif("blink")


    # DESATIVAÇÃO DO MENU
    def on_desativar(self):
        self.acordado = False
        self.entrando_em_soneca = False

    # RECEBE COMANDOS DE VOZ
    def comando_voz_callback(self, msg):
        if not self.ativo:
            return
        command = msg.data
        # WAKE WORD
        if command == "WAKE":
            self.get_logger().info("Wake word recebida no MENU.")
            self.acordado = True
            self.last_command = time.monotonic()
            self.gerenciador_gif.solicitar_gif("happy")
            return

        # Ignora comandos antes da wake word.
        if not self.acordado:
            return
        self.get_logger().info(f"Comando recebido: {command}!")
        self.last_command = time.monotonic()
        self.send_controle_estados_request(command)


    # VERIFICA INATIVIDADE
    def verificar_inatividade(self):
        if not self.ativo or not self.acordado:
            return
        if self.entrando_em_soneca:
            return

        tempo_inativo = time.monotonic() - self.last_command

        if tempo_inativo < self.inactivity_timeout:
            return

        self.get_logger().info(
            "Tempo de inatividade excedido. "
            "LISA entrando em modo soneca."
        )

        self.entrando_em_soneca = True

        future = self.send_controle_estados_request("MODO_SONECA")
        future.add_done_callback(self.soneca_request_callback)


    # RESPOSTA DA SOLICITAÇÃO DE SONECA
    def soneca_request_callback(self, future):
        try:
            response = future.result()

            if not response.sucesso:
                self.get_logger().warning("Não foi possível entrar no modo soneca.")
                self.entrando_em_soneca = False

        except Exception as e:
            self.get_logger().error(f"Erro ao solicitar modo soneca: {e}")
            self.entrando_em_soneca = False


    # IDENTIFICA RETORNO DA SONECA
    def estado_atual_sub_callback(self, msg):
        if msg.data == "MENU" and self.estado_anterior == "MODO_SONECA":
            self.retornando_da_soneca = True

        self.estado_anterior = msg.data
        
        super().estado_atual_sub_callback(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ModoMenuNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
