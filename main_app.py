import streamlit as st
import pandas as pd
import sqlite3
from sklearn.linear_model import LinearRegression
import numpy as np
import matplotlib.pyplot as plt

# --- 1. إعداد قاعدة البيانات ---
def init_db():
    conn = sqlite3.connect('pharmacy_inventory.db')
    c = conn.cursor()
    # جدول الأدوية والمبيعات
    c.execute('''CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drug_name TEXT,
                    day_number INTEGER,
                    units_sold INTEGER,
                    current_stock INTEGER)''')
    conn.commit()
    return conn

# --- 2. إعدادات واجهة المستخدم ---
st.set_page_config(page_title="نظام الصيدلية الذكي", page_icon="💊", layout="wide")
st.markdown("<style>.main {direction: rtl; text-align: right;}</style>", unsafe_allow_html=True)

st.title("🛡️ نظام إدارة وتنبؤ المخزون الطبي المحترف")
st.sidebar.header("⚙️ لوحة التحكم")

conn = init_db()

# --- 3. قسم إدخال البيانات (للمستخدم) ---
menu = ["لوحة التنبؤ", "إضافة مبيعات جديدة"]
choice = st.sidebar.selectbox("اختر العملية", menu)

if choice == "إضافة مبيعات جديدة":
    st.subheader("📝 تسجيل حركة دواء")
    with st.form("add_form"):
        drug = st.text_input("اسم الدواء (مثلاً: Insulin)").strip()
        day = st.number_input("رقم اليوم", min_value=1, step=1)
        sold = st.number_input("الكمية المباعة اليوم", min_value=0, step=1)
        stock = st.number_input("المخزون المتبقي", min_value=0, step=1)
        submit = st.form_submit_button("حفظ البيانات")
        
        if submit and drug:
            c = conn.cursor()
            c.execute("INSERT INTO sales (drug_name, day_number, units_sold, current_stock) VALUES (?,?,?,?)", 
                      (drug, day, sold, stock))
            conn.commit()
            st.success(f"تم حفظ بيانات {drug} بنجاح!")

elif choice == "لوحة التنبؤ":
    # جلب قائمة الأدوية الموجودة
    drugs_df = pd.read_sql("SELECT DISTINCT drug_name FROM sales", conn)
    
    if not drugs_df.empty:
        selected_drug = st.selectbox("اختر الدواء للتحليل", drugs_df['drug_name'])
        
        # جلب بيانات الدواء المختار
        query = f"SELECT * FROM sales WHERE drug_name = '{selected_drug}' ORDER BY day_number"
        df = pd.read_sql(query, conn)
        
        st.divider()
        col1, col2 = st.columns(2)
        
        with col1:
            st.write(f"📈 سجل مبيعات: {selected_drug}")
            st.dataframe(df[['day_number', 'units_sold', 'current_stock']].tail())

        # --- الذكاء الاصطناعي ---
        if len(df) > 1: # نحتاج يومين على الأقل للتنبؤ
            X = df[['day_number']]
            y = df['units_sold']
            model = LinearRegression().fit(X, y)
            
            next_day = df['day_number'].max() + 1
            pred = model.predict([[next_day]])[0]
            curr_stock = df['current_stock'].iloc[-1]
            
            with col2:
                st.subheader("🔮 توقعات الذكاء الاصطناعي")
                st.metric("الطلب المتوقع غداً", f"{int(pred)} علبة")
                
                days_to_depletion = curr_stock / pred if pred > 0 else 99
                if days_to_depletion < 3:
                    st.error(f"🚨 خطر! المخزون ينفد خلال {int(days_to_depletion)} أيام")
                else:
                    st.success(f"✅ المخزون كافٍ لمدة {int(days_to_depletion)} أيام")

            # الرسم البياني
            st.line_chart(df.set_index('day_number')[['units_sold', 'current_stock']])
        else:
            st.info("أضف بيانات ليومين على الأقل لتفعيل التنبؤ الذكي.")
    else:
        st.warning("لا توجد بيانات بعد. ابدأ بإضافة مبيعات من القائمة الجانبية.")

conn.close()