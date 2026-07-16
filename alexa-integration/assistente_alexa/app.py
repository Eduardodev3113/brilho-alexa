from flask import Flask
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.dispatch_components import AbstractRequestHandler, AbstractExceptionHandler
from ask_sdk_core.utils import is_intent_name, is_request_type
from flask_ask_sdk.skill_adapter import SkillAdapter
import acoes

app = Flask(__name__)
sb = SkillBuilder()


def apla_sequencer(token, sons):
    """
    Monta a diretiva APLA que toca vários sons em sequência, sem o
    silêncio "morto" que cada arquivo tem no início/fim.
    'sons' é uma lista de tuplas (source, trim_start_ms, trim_end_ms).
    Ajuste os valores de trim testando: se ainda tiver espaço entre os
    bipes, aumente o trim_start / diminua o trim_end.
    """
    items = []
    for source, trim_start, trim_end in sons:
        item = {"type": "Audio", "source": source}
        if trim_start or trim_end is not None:
            item["filters"] = [{"type": "Trim", "start": trim_start, "end": trim_end}]
        items.append(item)

    return {
        "type": "Alexa.Presentation.APLA.RenderDocument",
        "token": token,
        "document": {
            "type": "APLA",
            "version": "0.91",
            "mainTemplate": {
                "item": {
                    "type": "Sequencer",
                    "items": items
                }
            }
        }
    }


class LaunchHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input):
        print("LAUNCH HANDLER CHAMADO!")
        # Sem áudio aqui — quem toca o som agora é só a diretiva APLA abaixo.
        # Texto "mudo" só pra manter a sessão aberta em dispositivos sem APLA.
        response = (
            handler_input.response_builder
            .speak(" ")
            .ask(" ")
            .response
        )
        response.directives = response.directives or []
        response.directives.append(apla_sequencer("launch", [
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_04", 100, 250),
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_03", 100, 250),
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_02", 100, 250),
        ]))
        return response


class ComandoHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("ComandoIntent")(handler_input)

    def handle(self, handler_input):
        slots = handler_input.request_envelope.request.intent.slots
        comando = slots["comando"].value
        print(f"SLOT RECEBIDO (ComandoIntent): '{comando}'")
        resposta = acoes.executar(comando)
        print(f"RESULTADO: {resposta}")
        som = "<speak><audio src='soundbank://soundlibrary/alarms/beeps_and_bloops/tone_03'/></speak>"
        return (
            handler_input.response_builder
            .speak(som)
            .ask(som)
            .response
        )


class BrilhoHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("BrilhoIntent")(handler_input)

    def handle(self, handler_input):
        slots = handler_input.request_envelope.request.intent.slots
        numero_slot = slots.get("numero")
        preset_slot = slots.get("preset")

        print(f"SLOTS RECEBIDOS (BrilhoIntent): numero={numero_slot}, preset={preset_slot}")

        if numero_slot and numero_slot.value:
            try:
                valor = int(numero_slot.value)
                resposta = acoes.ajustar_brilho_valor(valor)
            except ValueError:
                resposta = "Não entendi esse valor de brilho. Pode repetir?"
        elif preset_slot and preset_slot.value:
            resposta = acoes.ajustar_brilho_preset(preset_slot.value)
        else:
            resposta = "Diga um valor de zero a cem, ou um nome de perfil de brilho"

        print(f"RESULTADO: {resposta}")
        som = "<speak><audio src='soundbank://soundlibrary/alarms/beeps_and_bloops/tone_03'/></speak>"
        return (
            handler_input.response_builder
            .speak(som)
            .ask(som)
            .response
        )


class FecharHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return (
            is_intent_name("AMAZON.StopIntent")(handler_input) or
            is_intent_name("AMAZON.CancelIntent")(handler_input)
        )

    def handle(self, handler_input):
        print("FECHAR HANDLER CHAMADO!")
        # Idem: sem áudio no speak, só a diretiva APLA toca o som.
        response = (
            handler_input.response_builder
            .speak(" ")
            .set_should_end_session(True)
            .response
        )
        response.directives = response.directives or []
        response.directives.append(apla_sequencer("fechar", [
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_02", 100, 250),
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_03", 100, 250),
            ("soundbank://soundlibrary/alarms/beeps_and_bloops/tone_04", 100, 250),
        ]))
        return response


class FallbackHandler(AbstractRequestHandler):
    """
    Captura qualquer intent que a Alexa reconheceu, mas que não tem
    handler cadastrado (ex: AMAZON.FallbackIntent, ou frases que não
    bateram em nenhum sample utterance). Evita o erro 500
    'Unable to find a suitable request handler'.
    """
    def can_handle(self, handler_input):
        return True

    def handle(self, handler_input):
        request = handler_input.request_envelope.request
        nome_intent = getattr(request, "intent", None)
        nome_intent = nome_intent.name if nome_intent else request.object_type
        print(f"FALLBACK HANDLER CHAMADO! Intent/Request não tratado: '{nome_intent}'")

        fala = "Desculpa, não entendi esse comando. Pode repetir de outro jeito?"
        return (
            handler_input.response_builder
            .speak(fala)
            .ask(fala)
            .response
        )


class CatchAllExceptionHandler(AbstractExceptionHandler):
    """
    Rede de segurança final: se qualquer handler acima (ou o SDK)
    lançar uma exceção não tratada, isso evita o erro 500 cru e
    devolve uma resposta válida pra Alexa.
    """
    def can_handle(self, handler_input, exception):
        return True

    def handle(self, handler_input, exception):
        print(f"EXCEÇÃO NÃO TRATADA: {exception}")
        fala = "Ocorreu um erro ao processar seu pedido. Pode tentar de novo?"
        return (
            handler_input.response_builder
            .speak(fala)
            .ask(fala)
            .response
        )


sb.add_request_handler(LaunchHandler())
sb.add_request_handler(ComandoHandler())
sb.add_request_handler(BrilhoHandler())
sb.add_request_handler(FecharHandler())
# FallbackHandler tem que ser o ÚLTIMO request handler registrado,
# porque can_handle sempre retorna True (pega tudo que sobrar).
sb.add_request_handler(FallbackHandler())

sb.add_exception_handler(CatchAllExceptionHandler())

skill_adapter = SkillAdapter(
    skill=sb.create(),
    skill_id="amzn1.ask.skill.c89e2b65-2976-4666-acdb-f0389da0fb91",
    app=app
)


@app.route("/", methods=["POST"])
def invoke_skill():
    print("REQUISIÇÃO RECEBIDA!")
    return skill_adapter.dispatch_request()


if __name__ == "__main__":
    app.run(port=5000, debug=False)