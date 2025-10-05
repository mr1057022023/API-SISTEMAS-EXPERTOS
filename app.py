import streamlit as st
import requests
import json

# Config
st.set_page_config(page_title="Buscar película - OMDb con traducción", layout="centered")
st.title("Buscar película - OMDb con traducción segura")

# Coloca tu API key directamente aquí
API_KEY = "2283d571"

# Endpoints y límites
OMDB_URL = "https://www.omdbapi.com/"
LIBRETRANSLATE_URL = "https://libretranslate.com/translate"
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
MAX_CHARS = 450

def split_text_into_chunks(text, max_chars=MAX_CHARS):
    words = text.split()
    chunks = []
    current = []
    current_len = 0
    for w in words:
        if current_len + len(w) + 1 <= max_chars:
            current.append(w)
            current_len += len(w) + 1
        else:
            chunks.append(" ".join(current))
            current = [w]
            current_len = len(w) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks

def translate_chunk_libre(chunk, source="auto", target="es", timeout=10):
    payload = {"q": chunk, "source": source, "target": target, "format": "text"}
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    try:
        resp = requests.post(LIBRETRANSLATE_URL, data=json.dumps(payload), headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.json().get("translatedText")
    except requests.exceptions.RequestException:
        return None

def translate_chunk_mymemory(chunk, source="EN", target="ES", timeout=10):
    try:
        params = {"q": chunk, "langpair": f"{source}|{target}"}
        resp = requests.get(MYMEMORY_URL, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json().get("responseData", {}).get("translatedText")
    except requests.exceptions.RequestException:
        return None

def translate_text_safe(text):
    if not text:
        return ""
    if len(text) <= MAX_CHARS:
        res = translate_chunk_libre(text)
        if res:
            return res
        res = translate_chunk_mymemory(text)
        return res or (text[:1000] + "..." if len(text) > 1000 else text)
    chunks = split_text_into_chunks(text, max_chars=MAX_CHARS)
    translated_chunks = []
    for chunk in chunks:
        tr = translate_chunk_libre(chunk)
        if tr is None:
            tr = translate_chunk_mymemory(chunk)
        if tr is None:
            short = text[:1000].rsplit(" ", 1)[0] + "..."
            return short
        translated_chunks.append(tr)
    return " ".join(translated_chunks)

@st.cache_data(ttl=3600)
def fetch_movie(title, api_key):
    params = {"apikey": api_key, "t": title, "plot": "full", "r": "json"}
    resp = requests.get(OMDB_URL, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()

# UI
title = st.text_input("Ingrese el título de la película:").strip()
use_translation = st.checkbox("Traducir sinopsis y metadatos a español", value=True)

if st.button("Buscar"):
    if not title:
        st.warning("Escribe el título de una película.")
    else:
        try:
            with st.spinner("Consultando OMDb..."):
                data = fetch_movie(title, API_KEY)
            if data.get("Response") == "False":
                st.error(f"No encontrado: {data.get('Error')}")
            else:
                st.subheader(f"{data.get('Title')} ({data.get('Year')})")
                genre = data.get("Genre", "N/A")
                director = data.get("Director", "N/A")
                actors = data.get("Actors", "N/A")
                runtime = data.get("Runtime", "N/A")
                plot = data.get("Plot", "N/A")

                if use_translation and plot and plot != "N/A":
                    with st.spinner("Traduciendo sinopsis..."):
                        plot_es = translate_text_safe(plot)
                else:
                    plot_es = plot

                if use_translation:
                    genre_es = translate_text_safe(genre) if genre and genre != "N/A" else genre
                    director_es = translate_text_safe(director) if director and director != "N/A" else director
                    actors_es = translate_text_safe(actors) if actors and actors != "N/A" else actors
                else:
                    genre_es, director_es, actors_es = genre, director, actors

                st.write(f"**Género:** {genre_es}")
                st.write(f"**Director:** {director_es}")
                st.write(f"**Actores:** {actors_es}")
                st.write(f"**Duración:** {runtime}")
                st.write(f"**Sinopsis (ES):** {plot_es}")
               
                poster = data.get("Poster")
                if poster and poster != "N/A":
                    st.image(poster, width=300)
        except requests.exceptions.RequestException as e:
            st.error(f"Error en la petición: {e}")
        except Exception as e:
            st.error(f"Ocurrió un error: {e}")
