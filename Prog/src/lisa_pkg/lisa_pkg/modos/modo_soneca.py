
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
        # CONTROLE DO DESPERTAR E DO LOOP
        self.acordando = False
        self.loop_request_pending = False
        self.loop_solicitado = False


    # ATIVAÇÃO DA SONECA
    def on_ativar(self):
        self.get_logger().info("LISA entrou em modo soneca.")
        self.acordando = False
        self.loop_request_pending = False
        self.loop_solicitado = False
        # Reproduz sleepy e inicia o loop após 8 segundos da confirmação de início do GIF.
        self.gerenciador_gif.solicitar_gif("sleepy",on_inicio=self.iniciar_timer_sono)
        # futuramente aqui serão solicitadas as animações dos motores


    # INICIA TIMER DO SONO
    def iniciar_timer_sono(self):
        if not self.ativo or self.acordando:
            return

        self.wait(8.0, self.iniciar_loop_sono)


    # INICIA LOOP DE SONO
    def iniciar_loop_sono(self):
        if not self.ativo or self.acordando:
            return

        self.get_logger().info("Iniciando animação de sono em loop.")

        self.loop_request_pending = True
        future = self.send_tela_request("start_loop:sleeping")
        future.add_done_callback(self.iniciar_loop_callback)


    # VERIFICA RESPOSTA DO INÍCIO DO LOOP
    def iniciar_loop_callback(self, future):
        self.loop_request_pending = False

        if not self.ativo:
            return

        try:
            response = future.result()

            if not response.sucesso:
                self.get_logger().warning("Não foi possível iniciar o loop de sono.")
                self.loop_solicitado = False

                if self.acordando:
                    self.send_controle_estados_request("MENU")

                return

            self.loop_solicitado = True
            self.get_logger().info("Loop de sono iniciado com sucesso.")

        except Exception as e:
            self.get_logger().error(f"Erro ao iniciar loop de sono: {e}")
            self.loop_solicitado = False

            if self.acordando:
                self.send_controle_estados_request("MENU")

            return

        # Se a wake word chegou enquanto o serviço ainda processava
        # o início do loop, interrompe o loop agora.
        if self.acordando:
            self.parar_loop_sono()


    # RECEBE COMANDOS DE VOZ
    def comando_voz_callback(self, msg):
        if not self.ativo:
            return

        if msg.data != "WAKE":
            return

        # Ignora novas wake words enquanto o despertar está em andamento.
        if self.acordando:
            return

        self.acordando = True
        self.get_logger().info("Wake word recebida. Acordando LISA.")

        # Se o início do loop ainda está sendo processado,
        # aguardamos a resposta antes de tentar interrompê-lo.
        if self.loop_request_pending:
            return

        self.parar_loop_sono()


    # INTERROMPE AS ANIMAÇÕES DE SONO
    def parar_loop_sono(self):
        if not self.ativo:
            return
        # Primeiro interrompe o GIF sleepy, caso ainda esteja rodando.
        future = self.send_tela_request("stop_once")
        future.add_done_callback(self.parar_loop_callback)


    def parar_loop_callback(self, future):
        if not self.ativo:
            return
        try:
            response = future.result()
            if not response.sucesso:
                self.get_logger().warning("Não foi possível interromper o GIF atual.")
        except Exception as e:
            self.get_logger().error(f"Erro ao interromper GIF atual: {e}")
        # Depois interrompe o loop sleeping.
        future = self.send_tela_request("stop_loop")
        future.add_done_callback(self.loop_parado_callback)


    # FINALIZA O DESPERTAR
    def loop_parado_callback(self, future):
        if not self.ativo:
            return
        try:
            response = future.result()
            if not response.sucesso:
                self.get_logger().warning("Não foi possível confirmar a interrupção do loop de sono.")
        except Exception as e:
            self.get_logger().error(f"Erro ao interromper loop de sono: {e}")
        self.loop_solicitado = False
        # Retorna ao MENU independentemente da resposta da tela.
        self.send_controle_estados_request("MENU")


    # DESATIVAÇÃO DA SONECA
    def on_desativar(self):
        self.acordando = False
        self.loop_request_pending = False
        self.loop_solicitado = False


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
