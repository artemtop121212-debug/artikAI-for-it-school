from openai import OpenAI
from aiogram import Router, types
from aiogram.filters import Command

router = Router()

client = OpenAI(
    api_key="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",
    base_url="https://api.groq.com/openai/v1"
)


@router.message(Command("ask"))
async def cmd_ask(message: types.Message):
    question = message.text.replace('/ask', '').strip()

    if not question:
        await message.answer("❌ Напиши вопрос после /ask")
        return

    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Ты ArtikAI, нейро-бот на Groq."},
                {"role": "user", "content": question}
            ]
        )

        answer = response.choices[0].message.content
        await message.answer(f"🤖 Ответ:\n\n{answer}", parse_mode='Markdown')

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)[:100]}")