#!/usr/bin/env python3

from std_msgs.msg import String
from lisa_interfaces.srv import ControleTela

import rclpy
from rclpy.node import Node
from ament_index_python.packages import get_package_share_directory

import os
import subprocess
import time

'''
Serviço de controle de tela da LISA

Mantém a tela da LISA ligada rodando o gif standard.gif em loop.
Pode ser requisitado para rodar outro gif (uma vez por requisição).
Só pode atender uma requisição a cada 3 segundos, pois isso evita de tocar um gif enquanto outro já está sendo executado.
Publica no tópico /controle/gif_finalizado o último gif que teve sua reprodução finalizada, para que os outros nós tenham 
conhecimento se o gif que eles solicitaram já finalizou.

    Servidor no serviço: /controle/controle_tela_service
        - Tipo da mensagem: lisa_interfaces/srv/ControleTela
            - request: string gif_desejado 
            - response: bool sucesso

    Tópico publicado: /controle/gif_finalizado
        - Tipo da mensagem: std_msgs/msg/String 

'''

class ControleTelaNode(Node):

    def __init__(self):
        super().__init__('controle_tela')

        self.base_path_ = os.path.join(get_package_share_directory("lisa_pkg"), 'telas')
        self.env_ = os.environ.copy()
        self.request_gif_process_ = None
        self.background_gif_process_ = None
        self.loop_gif_process_ = None

        self.last_request_time_ = time.time()
        self.request_cooldown_ = 3  # só pode atender a um novo request 3 segundos após o último 

        self.animation_check_timer_ = self.create_timer(0.1, self.check_animation) # checa constantemente se há uma animação sendo executada

        self.srv_ = self.create_service(ControleTela, '/controle/controle_tela_service', self.controle_tela_callback) 

        self.current_gif_name_ = None

        # Publica o nome do último GIF finalizado.
        self.gif_finalizado_publisher_ = self.create_publisher(String, "/controle/gif_finalizado", 10)

        if not self.start_background_gif_loop():
            self.get_logger().error("Erro durante a inicialização do gif de fundo (background)")
            return

        self.get_logger().info(f"Nó '{self.get_name()}' inicializado com sucesso.")


    def controle_tela_callback(self, request, response):
        gif_desejado = request.gif_desejado
        # INICIA UM GIF EM LOOP
        if gif_desejado.startswith("start_loop:"):
            gif_name = gif_desejado.removeprefix("start_loop:")
            response.sucesso = self.play_gif_endless_loop(gif_name)
            return response
        # INTERROMPE O GIF EM LOOP
        elif gif_desejado == "stop_loop":
            response.sucesso = self.stop_gif_endless_loop()
            return response
        # INTERROMPE O GIF ATUAL DE EXECUÇÃO ÚNICA
        elif gif_desejado == "stop_once":
            response.sucesso = self.stop_gif_once()
            return response
        # GIFS DE EXECUÇÃO ÚNICA
        if not self.can_play_gif():
            self.get_logger().info(f"Requisição '{gif_desejado}' negada (tela está em cooldown).")
            response.sucesso = False
            return response
        
        self.last_request_time_ = time.time()
        response.sucesso = self.play_gif_once(gif_desejado)
        return response


    def start_background_gif_loop(self):
        if self.background_gif_process_ is not None:
            self.get_logger().warn("Gif de fundo já está ativo.")
            return True
        
        background_gif_name = "standard.gif"
        background_gif_path = os.path.join(self.base_path_,background_gif_name)

        if not os.path.exists(background_gif_path):
            self.get_logger().error(f"Gif {background_gif_name} não encontrado.")
            return False

        command = ['mpv', '--cursor-autohide=always', '--fullscreen=yes', '--loop=inf', '--idle=yes', background_gif_path]

        self.background_gif_process_ = subprocess.Popen(command, env=self.env_, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.get_logger().info(f'Gif background {background_gif_name} iniciado.')
        return True


    def play_gif_once(self, gif_name):
        if not '.gif' in gif_name:
            gif_name += '.gif'

        gif_path = os.path.join(self.base_path_,gif_name)

        if not os.path.exists(gif_path):
            self.get_logger().error(f"Gif {gif_name} não encontrado. Requisição negada.")
            return False

        if self.request_gif_process_ is not None:
            if self.request_gif_process_.poll() is None:
                self.get_logger().info(f"Requisição '{gif_name}' negada: um gif já está sendo executado.")
                return False

        command = ['mpv', '--cursor-autohide=always', '--fullscreen=yes', '--loop-file=no', '--ontop=yes', gif_path]
        self.request_gif_process_ = subprocess.Popen(command, env=self.env_, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        self.current_gif_name_ = gif_name.removesuffix(".gif")
        
        self.get_logger().info(f'Gif {gif_name} iniciado.')

        return True


    def stop_gif_once(self):
        if self.request_gif_process_ is None:
            return True
        process = self.request_gif_process_
        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            self.get_logger().info("GIF de execução única interrompido.")
            return True
        except Exception as e:
            self.get_logger().error(f"Erro ao interromper GIF: {e}")
            return False


    def play_gif_endless_loop(self, gif_name):
        if self.loop_gif_process_ is not None:
            if self.loop_gif_process_.poll() is None:
                self.get_logger().info(f"Loop '{gif_name}' já está em execução.")
                return True
            self.loop_gif_process_ = None

        if not '.gif' in gif_name:
            gif_name += '.gif'

        gif_path = os.path.join(self.base_path_, gif_name)

        if not os.path.exists(gif_path):
            self.get_logger().error(f"Gif {gif_path} não encontrado.")
            return False

        command = ['mpv', '--cursor-autohide=always', '--fullscreen=yes', '--loop=inf', '--idle=yes', '--ontop=yes', gif_path]
        self.loop_gif_process_ = subprocess.Popen(command,env=self.env_,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.get_logger().info(f'Gif {gif_name} iniciado em loop.')
        return True


    def stop_gif_endless_loop(self):
        if self.loop_gif_process_ is None:
            return True
        process = self.loop_gif_process_
        self.loop_gif_process_ = None
        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            self.get_logger().info("Loop de GIF interrompido.")
            return True

        except Exception as e:
            self.get_logger().error(f"Erro ao interromper loop de GIF: {e}")
            return False


    def can_play_gif(self):
        # Enquanto houver um processo registrado, aguardamos check_animation() detectar sua finalização.
        if self.request_gif_process_ is not None:
            return False

        return (time.time() - self.last_request_time_) > self.request_cooldown_


    def check_animation(self):
        if self.request_gif_process_ is None:
            return

        if self.request_gif_process_.poll() is None:
            return

        self.get_logger().info(f"Gif '{self.current_gif_name_}' finalizado.")

        # Publica o nome do GIF que terminou.
        msg = String()
        msg.data = self.current_gif_name_
        self.gif_finalizado_publisher_.publish(msg)

        self.current_gif_name_ = None
        self.request_gif_process_ = None


    def destroy_node(self):
        if self.request_gif_process_:
            self.request_gif_process_.terminate()

        if self.background_gif_process_:
            self.background_gif_process_.terminate()

        if self.loop_gif_process_:
            self.loop_gif_process_.terminate()

        super().destroy_node()


def main():
    rclpy.init()
    node = ControleTelaNode()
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