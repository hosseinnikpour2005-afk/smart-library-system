import streamlit as st
import pandas as pd
import os
import requests
import plotly.express as px
from datetime import datetime, timedelta

# --- تنظیمات صفحه ---
st.set_page_config(page_title="سیستم مدیریت کتابخانه هوشمند", layout="wide", page_icon="📚")

# --- نام فایل دیتابیس ---
FILE_NAME = 'library_database.xlsx'

# --- استایل CSS پیشرفته ---
st.markdown("""
    <style>
    .book-card {
        background-color: #ffffff;
        border: 1px solid #e0e0e0;
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 20px;
        text-align: center;
        transition: transform 0.2s;
        height: 100%;
    }
    .book-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 15px rgba(0,0,0,0.1);
    }
    .book-img {
        border-radius: 8px;
        height: 180px;
        object-fit: cover;
        margin-bottom: 10px;
        width: 100%;
    }
    .status-badge {
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: bold;
        display: inline-block;
        margin-top: 5px;
    }
    .overdue {
        border: 2px solid #ff4b4b;
        background-color: #fff5f5;
    }
    </style>
""", unsafe_allow_html=True)


# --- توابع کمکی ---

def fetch_book_data(query):
    """جستجوی کتاب در گوگل بوکز"""
    try:
        url = f"https://www.googleapis.com/books/v1/volumes?q={query}"
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if 'items' in data:
                book = data['items'][0]['volumeInfo']
                title = book.get('title', query)
                authors = ", ".join(book.get('authors', ['ناشناس']))
                image = book.get('imageLinks', {}).get('thumbnail', 'https://via.placeholder.com/128x190?text=No+Cover')
                return title, authors, image, book.get('categories', ['عمومی'])[0]
    except:
        pass
    return query, "ناشناس", "https://via.placeholder.com/128x190?text=Offline", "عمومی"


def load_data():
    """بارگذاری داده‌ها و اصلاح ستون‌های گمشده"""
    # ستون‌های مورد نیاز سیستم جدید
    required_columns = ['ID', 'نام کتاب', 'نویسنده', 'موضوع', 'وضعیت', 'تصویر',
                        'گیرنده', 'تلفن', 'تاریخ امانت', 'مهلت برگشت']

    if not os.path.exists(FILE_NAME):
        # ساخت دیتابیس اولیه
        df = pd.DataFrame(columns=required_columns)
        # داده نمونه
        sample_data = {
            'ID': [1],
            'نام کتاب': ['Clean Code'],
            'نویسنده': ['Robert C. Martin'],
            'موضوع': ['Computers'],
            'وضعیت': ['موجود'],
            'تصویر': [
                'http://books.google.com/books/content?id=_i6bDeoCQzsC&printsec=frontcover&img=1&zoom=1&edge=curl&source=gbs_api'],
            'گیرنده': [None], 'تلفن': [None], 'تاریخ امانت': [None], 'مهلت برگشت': [None]
        }
        df = pd.DataFrame(sample_data)
        df.to_excel(FILE_NAME, index=False)
    else:
        df = pd.read_excel(FILE_NAME)
        # اگر فایل قدیمی باشد، ستون‌های جدید را اضافه می‌کنیم
        for col in required_columns:
            if col not in df.columns:
                df[col] = None

    return df


def save_data(df):
    df.to_excel(FILE_NAME, index=False)


# --- بدنه اصلی برنامه ---
def main():
    with st.sidebar:
        st.title("📚 کتابخانه من")
        st.markdown("نسخه پیشرفته (بدون SQL)")
        menu = st.radio("منو:", ["📊 داشبورد و آمار", "🔎 قفسه و امانت", "➕ ثبت کتاب جدید", "📝 مدیریت دستی"])

    df = load_data()
    today_str = str(datetime.now().date())

    # --- 1. داشبورد ---
    if menu == "📊 داشبورد و آمار":
        st.header("نمای کلی کتابخانه")

        # محاسبات آماری
        total_books = len(df)
        borrowed_books = df[df['وضعیت'] == 'امانت داده شده']

        # پیدا کردن تاخیری‌ها
        overdue_list = []
        if not borrowed_books.empty:
            # تبدیل ستون مهلت برگشت به تاریخ برای مقایسه
            # (فرض می‌کنیم فرمت تاریخ در اکسل YYYY-MM-DD ذخیره شده است)
            for index, row in borrowed_books.iterrows():
                if row['مهلت برگشت'] and str(row['مهلت برگشت']) < today_str:
                    overdue_list.append(row)

        overdue_count = len(overdue_list)

        # نمایش کارت‌های متریک
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("کل کتاب‌ها", total_books, border=True)
        c2.metric("موجود در قفسه", len(df[df['وضعیت'] == 'موجود']), border=True)
        c3.metric("امانت داده شده", len(borrowed_books), border=True)
        c4.metric("⚠️ دارای تاخیر", overdue_count, delta_color="inverse", border=True)

        st.markdown("---")

        # نمایش جدول بدهکاران (اگر کسی تاخیر دارد)
        if overdue_count > 0:
            st.error(f"🚨 {overdue_count} کتاب مهلت بازگشتشان گذشته است!")
            overdue_df = pd.DataFrame(overdue_list)
            st.dataframe(overdue_df[['نام کتاب', 'گیرنده', 'تلفن', 'مهلت برگشت']], use_container_width=True)

        # نمودارها
        col_chart1, col_chart2 = st.columns(2)
        with col_chart1:
            st.caption("وضعیت موجودی")
            if not df.empty:
                fig = px.pie(df, names='وضعیت', hole=0.5, color_discrete_sequence=px.colors.sequential.RdBu)
                st.plotly_chart(fig, use_container_width=True)

        with col_chart2:
            st.caption("محبوبیت موضوعات")
            if not df.empty:
                # حذف مقادیر خالی برای نمودار
                clean_genre = df['موضوع'].fillna('نامشخص')
                fig2 = px.bar(clean_genre.value_counts(), orientation='h', labels={'value': 'تعداد', 'index': 'موضوع'})
                st.plotly_chart(fig2, use_container_width=True)

    # --- 2. گالری و امانت ---
    elif menu == "🔎 قفسه و امانت":
        st.header("جستجو و مدیریت امانت")

        col_s1, col_s2 = st.columns([3, 1])
        search_term = col_s1.text_input("🔎 جستجو (نام کتاب، نویسنده، گیرنده...)", placeholder="مثلا: هری پاتر...")
        filter_status = col_s2.selectbox("فیلتر وضعیت", ["همه", "موجود", "امانت داده شده"])

        # فیلتر کردن دیتافریم
        filtered_df = df.copy()

        if search_term:
            mask = filtered_df.astype(str).apply(lambda x: x.str.contains(search_term, case=False)).any(axis=1)
            filtered_df = filtered_df[mask]

        if filter_status != "همه":
            filtered_df = filtered_df[filtered_df['وضعیت'] == filter_status]

        if filtered_df.empty:
            st.info("هیچ موردی یافت نشد.")
        else:
            # نمایش کارتی
            cols = st.columns(3)
            for i, (index, row) in enumerate(filtered_df.iterrows()):
                # بررسی تاخیر برای استایل
                is_overdue = False
                if row['وضعیت'] == 'امانت داده شده' and row['مهلت برگشت'] and str(row['مهلت برگشت']) < today_str:
                    is_overdue = True

                card_class = "book-card overdue" if is_overdue else "book-card"
                status_color = "#d4edda" if row['وضعیت'] == 'موجود' else ("#f8d7da" if is_overdue else "#fff3cd")
                status_text_color = "#155724" if row['وضعیت'] == 'موجود' else ("#721c24" if is_overdue else "#856404")

                with cols[i % 3]:
                    st.markdown(f"""
                        <div class="{card_class}">
                            <img src="{row['تصویر']}" class="book-img">
                            <h4 style="margin:10px 0 5px 0; font-size:16px;">{row['نام کتاب']}</h4>
                            <p style="color:#666; font-size:13px; margin-bottom:5px;">{row['نویسنده']}</p>
                            <span style="background-color:{status_color}; color:{status_text_color};" class="status-badge">
                                {row['وضعیت']} {('⚠️ تاخیر') if is_overdue else ''}
                            </span>
                        </div>
                    """, unsafe_allow_html=True)

                    # دکمه‌های عملیات
                    if row['وضعیت'] == 'موجود':
                        # پاپ‌آپ برای امانت دادن
                        with st.popover("📝 امانت دادن", use_container_width=True):
                            st.write(f"**{row['نام کتاب']}**")
                            with st.form(key=f"borrow_form_{row['ID']}"):
                                name = st.text_input("نام گیرنده")
                                phone = st.text_input("شماره تماس")
                                days = st.number_input("مدت امانت (روز)", min_value=1, value=7)
                                if st.form_submit_button("ثبت امانت"):
                                    if name:
                                        return_date = datetime.now() + timedelta(days=days)

                                        df.loc[df['ID'] == row['ID'], 'وضعیت'] = 'امانت داده شده'
                                        df.loc[df['ID'] == row['ID'], 'گیرنده'] = name
                                        df.loc[df['ID'] == row['ID'], 'تلفن'] = phone
                                        df.loc[df['ID'] == row['ID'], 'تاریخ امانت'] = str(datetime.now().date())
                                        df.loc[df['ID'] == row['ID'], 'مهلت برگشت'] = str(return_date.date())

                                        save_data(df)
                                        st.toast("امانت ثبت شد!", icon="✅")
                                        st.rerun()
                                    else:
                                        st.error("نام الزامی است!")

                    else:
                        # حالت بازگرداندن
                        st.info(f"دست: {row['گیرنده']}\nمهلت: {row['مهلت برگشت']}", icon="👤")
                        if st.button("🔄 بازگشت به کتابخانه", key=f"ret_{row['ID']}", use_container_width=True):
                            df.loc[df['ID'] == row['ID'], 'وضعیت'] = 'موجود'
                            df.loc[df['ID'] == row['ID'], 'گیرنده'] = None
                            df.loc[df['ID'] == row['ID'], 'تلفن'] = None
                            df.loc[df['ID'] == row['ID'], 'تاریخ امانت'] = None
                            df.loc[df['ID'] == row['ID'], 'مهلت برگشت'] = None

                            save_data(df)
                            st.toast("کتاب با موفقیت برگشت داده شد.", icon="✅")
                            st.rerun()

    # --- 3. افزودن کتاب ---
    elif menu == "➕ ثبت کتاب جدید":
        st.header("افزودن کتاب به مخزن")

        with st.container(border=True):
            col_in1, col_in2 = st.columns([4, 1])
            query = col_in1.text_input("نام کتاب را وارد کنید (انگلیسی نتایج بهتری دارد):")

            if col_in2.button("🔍 جستجو آنلاین", use_container_width=True) and query:
                with st.spinner("در حال دریافت اطلاعات..."):
                    title, author, img, cat = fetch_book_data(query)
                    st.session_state['new_book_data'] = {
                        'title': title, 'author': author, 'img': img, 'cat': cat
                    }

        # نمایش پیش‌نمایش اگر دیتایی پیدا شده باشد
        if 'new_book_data' in st.session_state:
            data = st.session_state['new_book_data']
            col_img, col_info = st.columns([1, 3])

            with col_img:
                st.image(data['img'], width=150)

            with col_info:
                st.subheader(data['title'])
                st.write(f"**نویسنده:** {data['author']}")
                st.write(f"**دسته‌بندی:** {data['cat']}")

                if st.button("✅ تایید و افزودن به لیست"):
                    new_id = df['ID'].max() + 1 if not df.empty else 1
                    new_row = {
                        'ID': new_id,
                        'نام کتاب': data['title'],
                        'نویسنده': data['author'],
                        'موضوع': data['cat'],
                        'وضعیت': 'موجود',
                        'تصویر': data['img'],
                        'گیرنده': None, 'تلفن': None, 'تاریخ امانت': None, 'مهلت برگشت': None
                    }
                    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                    save_data(df)
                    st.success(f"کتاب '{data['title']}' اضافه شد!")
                    del st.session_state['new_book_data']
                    st.rerun()

    # --- 4. مدیریت دستی ---
    elif menu == "📝 مدیریت دستی":
        st.header("ویرایش مستقیم دیتابیس (Excel)")
        st.warning("تغییرات در اینجا مستقیم روی فایل اعمال می‌شود. دقت کنید!")

        edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True)

        if st.button("💾 ذخیره تغییرات جدول"):
            save_data(edited_df)
            st.success("دیتابیس آپدیت شد.")


if __name__ == "__main__":
    main()