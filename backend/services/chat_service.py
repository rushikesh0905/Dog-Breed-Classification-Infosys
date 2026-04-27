from chatbot import generate_chat_response


def build_chat_response(message, breed_info, session_id, top_prediction=None):
    return generate_chat_response(
        message=message,
        breed_info=breed_info,
        session_id=session_id,
        top_prediction=top_prediction,
    )
