
#!/usr/bin/env python3

from std_msgs.msg import String

from lisa_pkg.modos.modo_base import ModoBaseNode

import rclpy

'''
Modo Soneca

Controla o comportamento da LISA enquanto está dormindo.

Responsabilidades:
- Reproduzir a animação de início do sono.
- Iniciar o GIF sleeping em loop.
- Detectar wake words.
- Interromper a animação de sono.
- Retornar ao MENU após despertar.

    Tópico inscrito: /visao/comando_voz
        - Tipo da mensagem: std_msgs/msg/String

'''

class ModoSonecaNode(ModoBaseNode):

    def __init__(self):
        super().__init__("modo_soneca")
        # TÓPICO DE COMANDOS DE VOZ
        self.comando_voz_subscription_ = self.create_subscription(String,"/visao/comando_voz",self.comando_voz_callback,10)

    # ATIVAÇÃO DA SONECA
    def on_ativar(self):
        self.get_logger().info("LISA entrou em modo soneca.")
        # Reproduz sleepy e inicia o loop após 8 segundos da confirmação de início do GIF.
        self.gerenciador_gif.solicitar_gif("sleepy",on_inicio=self.iniciar_timer_sono)
        # futuramente aqui serão solicitadas as animações dos motores


    # INICIA TIMER DO SONO
    def iniciar_timer_sono(self):
        if not self.ativo:
            return
        self.wait(8.0, self.iniciar_loop_sono)


    # INICIA LOOP DE SONO
    def iniciar_loop_sono(self):
        if not self.ativo:
            return

        self.get_logger().info("Iniciando animação de sono em loop.")
        self.send_tela_request("start_loop:sleeping")


    # RECEBE COMANDOS DE VOZ
    def comando_voz_callback(self, msg):
        if not self.ativo:
            return

        if msg.data != "WAKE":
            return

        self.get_logger().info("Wake word recebida. Acordando LISA.")

        # Interrompe o loop de sono antes de retornar ao MENU.
        future = self.send_tela_request("stop_loop")
        future.add_done_callback(self.loop_parado_callback)


    # FINALIZA O DESPERTAR
    def loop_parado_callback(self, future):
        try:
            response = future.result()

            if not response.sucesso:
                self.get_logger().warning("Não foi possível confirmar a interrupção do loop de sono.")

        except Exception as e:
            self.get_logger().error(f"Erro ao interromper loop de sono: {e}")

        # Retorna ao MENU independentemente da resposta da tela.
        self.send_controle_estados_request("MENU")


def main(args=None):
    rclpy.init(args=args)
    node = ModoSonecaNode()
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
