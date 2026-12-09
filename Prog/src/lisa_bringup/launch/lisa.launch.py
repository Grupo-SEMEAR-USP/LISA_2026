from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    ld = LaunchDescription()

    micro_ros_agent = Node(
        package='micro_ros_agent',
        executable='micro_ros_agent',
        name='micro_ros_agent',
        arguments=["serial", "--dev", "/dev/ttyACM0"]
    )

    controle_animacao = Node(
        package="lisa_pkg",
        executable="controle_animacao"
    )

    controle_estados = Node(
        package="lisa_pkg",
        executable="controle_estados"
    )

    controle_tela = Node(
        package="lisa_pkg",
        executable="controle_tela"
    )

    camera_publisher = Node(
        package="lisa_pkg",
        executable="camera_publisher",
        parameters=[
            {"fps": 10},
            {"frame_w": 320},
            {"frame_h": 240},
            {"mostrar_camera": False}
        ]
    )

    detector_gestos = Node(
        package="lisa_pkg",
        executable="detector_gestos",
        parameters=[
            {"mostrar_landmarks": False}
        ]
    )

    detector_pose = Node(
        package="lisa_pkg",
        executable="detector_pose",
        parameters=[
            {"mostrar_landmarks": False}
        ]
    )
    
    detector_comandos_de_voz = Node(
        package="lisa_pkg",
        executable="detector_comandos_de_voz"
    )

    menu = Node(
        package="lisa_pkg",
        executable="menu"
    )

    modo_gestos = Node(
        package="lisa_pkg",
        executable="modo_gestos"
    )

    modo_desenho = Node(
        package="lisa_pkg",
        executable="modo_desenho",
        # parameters=[
        #    {"display_width": 800},
        #    {"display_height" : 480}
        # ]
    )

    modo_tropelo = Node(
        package="lisa_pkg",
        executable="modo_tropelo"
    )

    modo_aura = Node(
        package="lisa_pkg",
        executable="modo_aura"
    )

    modo_lisa_ensina = Node(
        package="lisa_pkg",
        executable="modo_lisa_ensina"
    )

    modo_soneca = Node(
        package="lisa_pkg",
        executable="modo_soneca"
    )

    ld.add_action(micro_ros_agent)
    ld.add_action(controle_animacao)
    ld.add_action(controle_estados)
    ld.add_action(controle_tela)
    ld.add_action(camera_publisher)
    ld.add_action(detector_gestos)
    ld.add_action(detector_comandos_de_voz)
    ld.add_action(detector_pose)
    ld.add_action(menu)
    ld.add_action(modo_gestos)
    ld.add_action(modo_desenho)
    ld.add_action(modo_tropelo)
    ld.add_action(modo_aura)
    ld.add_action(modo_lisa_ensina)
    ld.add_action(modo_soneca)

    return ld