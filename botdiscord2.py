import discord
from discord.ext import tasks, commands
import requests
import asyncio

# Configuración de Intents
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ==========================================
# CONFIGURACIÓN: Tus datos integrados
# ==========================================
CHANNEL_ID = int(os.environ.get("CHANNEL_ID"))
BOT_TOKEN = os.environ.get("BOT_TOKEN")
# ==========================================

# Conjunto para llevar registro de los juegos ya anunciados
juegos_anunciados = set()

def obtener_todas_las_ofertas():
    """Consulta las categorías de Steam y extrae las ofertas basándose en el formato real de la API."""
    url = "https://store.steampowered.com/api/featuredcategories/?l=spanish"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            ofertas = []
            
            items_totales = []
            
            # Recorremos todas las secciones del JSON para extraer los items de forma limpia
            for key, value in data.items():
                if isinstance(value, dict) and "items" in value:
                    for item in value["items"]:
                        if isinstance(item, dict):
                            items_totales.append(item)

            vistos = set()
            for item in items_totales:
                app_id = item.get("id")
                if not app_id or app_id in vistos:
                    continue
                vistos.add(app_id)
                
                nombre = item.get("name")
                
                # Leemos los campos exactos de la estructura de Steam
                es_descuento = item.get("discounted", True)  # Algunos items pueden no tener este campo, asumimos True si no está
                descuento = item.get("discount_percent", 0)
                
                raw_original = item.get("original_price")
                raw_final = item.get("final_price")
                
                # Conversión segura de centavos a euros
                precio_original = (raw_original / 100) if isinstance(raw_original, (int, float)) else 0
                precio_final = (raw_final / 100) if isinstance(raw_final, (int, float)) else 0
                
                # Usamos la imagen grande o la de cabecera
                imagen = item.get("large_capsule_image") or item.get("header_image")
                
                # Filtramos por los que tengan descuento real del 25% o más
                if "Hentai" in nombre or "furry" in nombre or "porn" in nombre or "erotic" in nombre or "adult" in nombre:
                    continue
                if es_descuento and descuento and descuento >= 33:
                    ofertas.append({
                        "id": app_id,
                        "nombre": nombre,
                        "descuento": descuento,
                        "original": precio_original,
                        "final": precio_final,
                        "imagen": imagen,
                        "url": f"https://store.steampowered.com/app/{app_id}"
                    })
            return ofertas
    except Exception as e:
        print(f"Error al conectar con Steam: {e}")
    return []

@bot.event
async def on_ready():
    print(f"¡Bot conectado como {bot.user}!")
    revisar_ofertas.start()

@tasks.loop(hours=24)
async def revisar_ofertas():
    canal = bot.get_channel(CHANNEL_ID)
    if not canal:
        print("No se encontró el canal especificado.")
        return

    ofertas = obtener_todas_las_ofertas()
    
    contador = 0
    for juego in ofertas:
        if juego["id"] not in juegos_anunciados:
            juegos_anunciados.add(juego["id"])
            
            embed = discord.Embed(
                title="🔥 ¡Oferta Destacada en Steam!",
                description=f"**[{juego['nombre']}]({juego['url']})**",
                color=discord.Color.orange()
            )
            embed.add_field(name="Descuento", value=f"-{juego['descuento']}%", inline=True)
            embed.add_field(name="Precio", value=f"~~{juego['original']}€~~ **{juego['final']}€**", inline=True)
            
            if juego["imagen"]:
                embed.set_image(url=juego["imagen"])
                
            embed.set_footer(text="Steam Deals Bot")
            
            await canal.send(embed=embed)
            contador += 1
            
            await asyncio.sleep(1.5)
            
            if contador >= 50:
                break

@revisar_ofertas.before_loop
async def before_revisar_ofertas():
    await bot.wait_until_ready()

bot.run(BOT_TOKEN)