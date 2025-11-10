import streamlit as st
import requests
import pandas as pd
import time
from datetime import datetime
import urllib.parse

st.set_page_config(page_title="Crypto Signals - Prudente", layout="wide")

# -------------------- Schermata di benvenuto con estetica migliorata --------------------
if 'start_app' not in st.session_state:
    st.session_state['start_app'] = False

if not st.session_state['start_app']:
    # Banner colorato
    st.markdown("""
    <div style='background-color:#f0f2f6;padding:30px;border-radius:15px'>
        <h1 style='text-align:center'>👋 Benvenuto in Crypto Signals</h1>
        <p style='text-align:center;font-size:18px'>Strategia prudente con EMA30 e RSI14<br>
        Comandi pronti da copiare su Nexo</p>
    </div>
    """, unsafe_allow_html=True)

    # Feature card con emoji
    st.markdown("""
    <div style='display:flex;justify-content:space-around;margin-top:20px'>
        <div style='text-align:center;padding:15px;border-radius:10px;background-color:#e0f7fa;width:30%'>
            🚀 Analisi tecnica base con EMA30 e RSI14
        </div>
        <div style='text-align:center;padding:15px;border-radius:10px;background-color:#fff9c4;width:30%'>
            📋 Comandi pronti da copiare su Nexo
        </div>
        <div style='text-align:center;padding:15px;border-radius:10px;background-color:#ffe0b2;width:30%'>
            💰 Decidi tu sempre l'importo da investire
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.image("https://i.imgur.com/6aP1fBk.png", caption="Crypto Signals", use_column_width=True)

    # Pulsante centrato per iniziare l'app
    if st.button("Inizia l'analisi", key='start_button'):
        st.session_state['start_app'] = True

    # Pulsante condivisione WhatsApp in alto a destra
    app_url = "https://crypto-signals-app-samcryptowylde.streamlit.app/"
    message = f"Guarda questa fantastica app di segnali crypto: {app_url}"
    whatsapp_url = f"https://api.whatsapp.com/send?text={urllib.parse.quote(message)}"

    col1, col2 = st.columns([6,1])
    with col2:
        st.markdown(f"[💬 Condividi su WhatsApp]({whatsapp_url})", unsafe_allow_html=True)

# -------------------- App originale --------------------
if st.session_state['start_app']:
    st.title('Crypto Signals — Strategia PRUDENTE')
    st.caption('Analisi tecnica base (EMA30 + RSI14). Genera comandi pronti da copiare su Nexo.')

    # Sidebar impostazioni
    with st.sidebar:
        st.header('Impostazioni')
        max_coins = st.number_input('Numero massimo di coin da analizzare (top market cap)', min_value=10, max_value=200, value=60, step=10)
        top_n = st.number_input('Quante raccomandazioni vuoi (top N)?', min_value=1, max_value=10, value=3)
        days = st.selectbox('Storico per calcoli (giorni)', options=[30,60,90,120], index=1)
        refresh = st.button('Analizza adesso')

    st.markdown('---')

    col1, col2 = st.columns([2,1])

    with col1:
        st.subheader('Panoramica mercati (top {})'.format(max_coins))
        st.write('Dati aggiornati da CoinGecko — ultimo aggiornamento: {}'.format(datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')))

    with col2:
        st.subheader('Istruzioni rapide')
        st.write("""1) Premi "Analizza adesso" per ottenere le raccomandazioni
2) Copia il comando generato e incollalo su Nexo per eseguire manualmente
3) Decidi tu l'importo da investire""")

    # Tutte le funzioni helper e il resto del codice dell'app originale
    def fetch_markets(vs_currency='usd', per_page=50, page=1):
        url = 'https://api.coingecko.com/api/v3/coins/markets'
        params = {'vs_currency': vs_currency,'order':'market_cap_desc','per_page':per_page,'page':page,'price_change_percentage':'24h'}
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        return r.json()

    def fetch_price_history(coin_id, days=60, vs_currency='usd'):
        url = f'https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart'
        params = {'vs_currency': vs_currency, 'days': days}
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        prices = data.get('prices', [])
        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df = df.set_index('timestamp')
        return df

    def ema(series, span):
        return series.ewm(span=span, adjust=False).mean()

    def rsi(series, period=14):
        delta = series.diff()
        up = delta.clip(lower=0)
        down = -1 * delta.clip(upper=0)
        ma_up = up.ewm(alpha=1/period, adjust=False).mean()
        ma_down = down.ewm(alpha=1/period, adjust=False).mean()
        rs = ma_up / ma_down
        return 100 - (100 / (1 + rs))

    def analyze_coin(coin_id, coin_symbol, days=60):
        try:
            df = fetch_price_history(coin_id, days=days)
        except Exception:
            return None
        if df.empty or len(df) < 20:
            return None
        df['ema30'] = ema(df['price'], span=30)
        df['rsi14'] = rsi(df['price'], period=14)
        current_price = float(df['price'].iloc[-1])
        current_ema30 = float(df['ema30'].iloc[-1])
        current_rsi14 = float(df['rsi14'].iloc[-1])
        momentum_pct = (current_price / current_ema30 - 1) * 100 if current_ema30 != 0 else 0
        score = 0.0
        if current_price >= current_ema30: score += 50
        if current_rsi14 < 50: score += max(0, 50 - current_rsi14)
        score += max(-20, min(20, momentum_pct))
        return {'id': coin_id,'symbol': coin_symbol.upper(),'price': current_price,'ema30': current_ema30,'rsi14': current_rsi14,'momentum_pct': momentum_pct,'score': score,'df': df}

    if 'last_run' not in st.session_state:
        st.session_state['last_run'] = 0

    if refresh or (time.time() - st.session_state['last_run'] > 60*60):
        st.session_state['last_run'] = time.time()
        try:
            markets = fetch_markets(per_page=max_coins)
        except Exception as e:
            st.error('Errore fetching markets: {}'.format(e))
            st.stop()
        coins_to_analyze = [(m['id'], m['symbol']) for m in markets]
        progress = st.progress(0)
        results = []
        for i, (cid, sym) in enumerate(coins_to_analyze):
            info = analyze_coin(cid, sym, days=days)
            if info:
                results.append(info)
            progress.progress(int((i+1)/len(coins_to_analyze)*100))
        if not results:
            st.warning('Nessun dato calcolabile — riprova più tardi.')
            st.stop()
        df_results = pd.DataFrame([{ 'symbol': r['symbol'],'price': r['price'],'ema30': r['ema30'],'rsi14': r['rsi14'],'momentum_pct': r['momentum_pct'],'score': r['score']} for r in results])
        df_sorted = df_results.sort_values(by='score', ascending=False).reset_index(drop=True)
        st.session_state['results'] = results
        st.session_state['df_sorted'] = df_sorted

    if 'df_sorted' in st.session_state:
        df_sorted = st.session_state['df_sorted']
        st.subheader('Top selezionate dalla strategia prudente')
        st.dataframe(df_sorted[['symbol','price','ema30','rsi14','momentum_pct','score']].round(4))
        top = df_sorted.head(int(top_n))
        st.markdown('---')
        st.subheader(f'I migliori {int(top_n)} candidati per ACQUISTO (PRUDENTE)')
        for _, row in top.iterrows():
            symbol = row['symbol']
            info = next((r for r in st.session_state['results'] if r['symbol'] == symbol), None)
            if not info: continue
            price = info['price']
            rsi_v = info['rsi14']
            ema_v = info['ema30']
            entry_price = round(price * 0.995, 8)
            stop_loss = round(entry_price * 0.95, 8)
            take_profit = round(entry_price * 1.08, 8)
            st.markdown(f"**{symbol} — Prezzo attuale:** {price:.6f} USD — **RSI14:** {rsi_v:.2f} — **EMA30:** {ema_v:.6f}")
            st.markdown('**Motivazione:**')
            reasons = []
            if price >= ema_v: reasons.append('Trend sopra EMA30 (tendenza rialzista)')
            else: reasons.append('Prezzo sotto EMA30 (attenzione)')
            if rsi_v < 35: reasons.append('RSI basso → potenziale punto d\'ingresso')
            elif rsi_v < 50: reasons.append('RSI neutro → spazio di crescita')
            else: reasons.append('RSI alto → rischio di ipercomprato')
            for r in reasons: st.write('- ' + r)
            st.code(f"BUY {symbol} at market price <= {entry_price} USD\nSTOP LOSS: {stop_loss} USD\nTAKE PROFIT: {take_profit} USD")
            one_liner = f"BUY {symbol} when price <= {entry_price} // STOP {stop_loss} // TP {take_profit}"
            st.text_area(label='Comando pronto da copiare (usa copia/incolla su Nexo)', value=one_liner, height=70)
            st.markdown('---')
        st.info('Questi comandi sono suggerimenti generati automaticamente con una strategia prudente. Decidi sempre tu l\'importo e verifica su Nexo prima di confermare.')
        st.subheader('Grafico storico — seleziona una coin per dettaglio')
        symbols = [r['symbol'] for r in st.session_state['results']]
        sel = st.selectbox('Seleziona coin', options=symbols)
        sel_info = next((r for r in st.session_state['results'] if r['symbol'] == sel), None)
        if sel_info:
            df_plot = sel_info['df'].copy()
            df_plot = df_plot.tail(200)
            st.line_chart(df_plot['price'])
            st.line_chart(df_plot['ema30'])
    else:
        st.write('Premi "Analizza adesso" nella barra laterale per iniziare.')
    st.markdown('---')
    st.caption('Disclaimer: questo strumento fornisce solo suggerimenti tecnici di carattere informativo. Non è una consulenza finanziaria. Controlla sempre le tue operazioni prima di eseguirle su Nexo.')
