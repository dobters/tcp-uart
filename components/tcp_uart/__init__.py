from typing import Any

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.components import binary_sensor, sensor, socket, text_sensor, uart
from esphome.components.const import CONF_DATA_BITS, CONF_PARITY, CONF_STOP_BITS
from esphome.const import (
    CONF_BAUD_RATE,
    CONF_ID,
    CONF_PORT,
    DEVICE_CLASS_CONNECTIVITY,
    ENTITY_CATEGORY_DIAGNOSTIC,
    STATE_CLASS_TOTAL_INCREASING,
)
from esphome.types import ConfigType

DEPENDENCIES = ["network", "socket"]
AUTO_LOAD = ["uart", "binary_sensor", "sensor", "text_sensor", "socket"]
MULTI_CONF = True

tcp_uart_ns = cg.esphome_ns.namespace("tcp_uart")
TcpUart = tcp_uart_ns.class_("TcpUart", uart.UARTComponent, cg.Component)

CONF_HOST = "host"
CONF_ROLE = "role"
CONF_PROTOCOL = "protocol"
CONF_RECONNECT_INTERVAL = "reconnect_interval"
CONF_CONNECTED = "connected"
CONF_ADDRESS = "address"
CONF_TIMEOUT = "timeout"
CONF_DISCONNECTS = "disconnects"
CONF_ALLOWED_HOSTS = "allowed_hosts"
CONF_MAX_CLIENTS = "max_clients"


def _validate(config: ConfigType) -> ConfigType:
    if config[CONF_ROLE] == "server" and CONF_HOST in config:
        raise cv.Invalid("host is only used when role is client", path=[CONF_HOST])
    if config[CONF_ROLE] == "client" and CONF_HOST not in config:
        raise cv.Invalid("host is required when role is client", path=[CONF_HOST])
    if config[CONF_ROLE] == "client" and CONF_ALLOWED_HOSTS in config:
        raise cv.Invalid(
            "allowed_hosts is only used when role is server", path=[CONF_ALLOWED_HOSTS]
        )
    max_clients = config.get(CONF_MAX_CLIENTS, 1)
    assert isinstance(max_clients, int)
    if CONF_MAX_CLIENTS in config and (
        config[CONF_ROLE] != "server" or config[CONF_PROTOCOL] != "modbus"
    ):
        raise cv.Invalid("max_clients requires a Modbus TCP server", path=[CONF_MAX_CLIENTS])
    if config[CONF_ROLE] == "server":
        socket.consume_sockets(1, "tcp_uart", socket.SocketType.TCP_LISTEN)(config)
    socket.consume_sockets(max_clients, "tcp_uart")(config)
    return config


ITEM_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(TcpUart),
            cv.Optional(CONF_ROLE, default="client"): cv.one_of("client", "server", lower=True),
            cv.Optional(CONF_PROTOCOL, default="raw"): cv.one_of("raw", "modbus", lower=True),
            cv.Optional(CONF_HOST): cv.string,
            cv.Required(CONF_PORT): cv.port,
            cv.Optional(CONF_BAUD_RATE, default=9600): cv.int_range(min=1),
            cv.Optional(CONF_DATA_BITS, default=8): cv.int_range(min=5, max=8),
            cv.Optional(CONF_PARITY, default="NONE"): cv.enum(uart.UART_PARITY_OPTIONS, upper=True),
            cv.Optional(CONF_STOP_BITS, default=1): cv.one_of(1, 2, int=True),
            cv.Optional(
                CONF_RECONNECT_INTERVAL, default="5s"
            ): cv.positive_time_period_milliseconds,
            cv.Optional(CONF_TIMEOUT, default="0s"): cv.positive_time_period_milliseconds,
            cv.Optional(CONF_MAX_CLIENTS): cv.int_range(min=1, max=16),
            cv.Optional(CONF_ALLOWED_HOSTS): cv.ensure_list(cv.string),
            cv.Optional(CONF_CONNECTED): binary_sensor.binary_sensor_schema(
                device_class=DEVICE_CLASS_CONNECTIVITY,
                entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
            ),
            cv.Optional(CONF_DISCONNECTS): sensor.sensor_schema(
                accuracy_decimals=0,
                state_class=STATE_CLASS_TOTAL_INCREASING,
                entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
            ),
            cv.Optional(CONF_ADDRESS): text_sensor.text_sensor_schema(
                entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
                icon="mdi:ip-network",
            ),
        }
    ).extend(cv.COMPONENT_SCHEMA),
    _validate,
)


CONFIG_SCHEMA = cv.All(cv.require_esphome_version(2026, 10, 0), ITEM_SCHEMA)


async def to_code(config: dict[str, Any]) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_server(config[CONF_ROLE] == "server"))
    cg.add(var.set_modbus(config[CONF_PROTOCOL] == "modbus"))
    cg.add(var.set_port(config[CONF_PORT]))
    if CONF_MAX_CLIENTS in config:
        cg.add(var.set_max_clients(config[CONF_MAX_CLIENTS]))
    cg.add(var.set_reconnect_interval(config[CONF_RECONNECT_INTERVAL]))
    cg.add(var.set_timeout(config[CONF_TIMEOUT]))
    if (host := config.get(CONF_HOST)) is not None:
        cg.add(var.set_host(host))
    for host in config.get(CONF_ALLOWED_HOSTS, []):
        cg.add(var.add_allowed(host))
    binary_sensors = binary_sensor.sub_binary_sensors(config)
    await binary_sensors(CONF_CONNECTED, var.set_connected_sensor)
    sensors = sensor.sub_sensors(config)
    await sensors(CONF_DISCONNECTS, var.set_drop_sensor)
    text_sensors = text_sensor.sub_text_sensors(config)
    await text_sensors(CONF_ADDRESS, var.set_address_sensor)
    cg.add(var.set_baud_rate(config[CONF_BAUD_RATE]))
    cg.add(var.set_data_bits(config[CONF_DATA_BITS]))
    cg.add(var.set_stop_bits(config[CONF_STOP_BITS]))
    cg.add(var.set_parity(config[CONF_PARITY]))
    cg.add(var.set_rx_buffer_size(1024))
