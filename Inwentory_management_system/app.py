import streamlit as st
import sqlite3
import pandas as pd

# データベースの初期設定
def init_db():
    conn = sqlite3.connect('stock.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            quantity INTEGER,
            threshold INTEGER
        )
    ''')
    conn.commit()
    return conn, cursor

conn, cursor = init_db()

# --- 画面の構築 ---
st.title("📦 スマート在庫マスター")

# サイドバー：新規登録
st.sidebar.header("新規アイテム登録")
new_name = st.sidebar.text_input("商品名")
new_qty = st.sidebar.number_input("現在の在庫", min_value=0, value=5)
new_limit = st.sidebar.number_input("補充のしきい値", min_value=0, value=2)

if st.sidebar.button("登録する"):
    if new_name:
        cursor.execute('INSERT INTO items (name, quantity, threshold) VALUES (?, ?, ?)', 
                       (new_name, new_qty, new_limit))
        conn.commit()
        st.sidebar.success(f"{new_name} を登録しました！")
        st.rerun()

# メイン画面：在庫一覧
st.subheader("現在の在庫状況")
df = pd.read_sql_query("SELECT * FROM items", conn)
st.dataframe(df, use_container_width=True)

# ⭐ 改良：在庫のクイック操作ボタン（3列グリッド表示）
if not df.empty:
    st.write("---")
    st.caption("クイック在庫操作")
    
    # 1. データを3個ずつのグループに分ける計算
    n_cols = 3
    for i in range(0, len(df), n_cols):
        # 3つの列を作成
        cols = st.columns(n_cols)
        
        # 2. その行に含まれる最大3つのデータを取得
        batch = df.iloc[i : i + n_cols]
        
        # 3. 列とデータをペアにして表示
        for col, (_, row) in zip(cols, batch.iterrows()):
            with col:
                # 商品名と現在数を太字で表示
                st.markdown(f"**{row['name']}** \n(在庫: {row['quantity']})")
                
                # ボタンをさらにその中で横に2つ並べる
                b1, b2 = st.columns(2)
                if b1.button(f"＋1", key=f"add_{row['id']}"):
                    cursor.execute('UPDATE items SET quantity = quantity + 1 WHERE id = ?', (row['id'],))
                    conn.commit()
                    st.rerun()
                
                if b2.button(f"－1", key=f"dec_{row['id']}"):
                    if row['quantity'] > 0:
                        cursor.execute('UPDATE items SET quantity = quantity - 1 WHERE id = ?', (row['id'],))
                        conn.commit()
                        st.rerun()
                # 縦の隙間を作る
                st.write("")
                
# メイン画面：買い物リスト（アラート）
st.subheader("🛒 買い物リスト（不足分）")
low_stock_df = df[df['quantity'] <= df['threshold']]
if not low_stock_df.empty:
    st.warning(f"{len(low_stock_df)} 個の商品が不足しています！")
    st.table(low_stock_df[['name', 'quantity', 'threshold']])
else:
    st.success("全ての在庫が十分です。")

# 削除機能（おまけ）
st.divider()
item_to_delete = st.selectbox("削除するアイテムを選択", df['name'].tolist() if not df.empty else [])
if st.button("選択したアイテムを削除"):
    cursor.execute('DELETE FROM items WHERE name = ?', (item_to_delete,))
    conn.commit()
    st.rerun()