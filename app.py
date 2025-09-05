import streamlit as st 
import pandas as pd
import mysql.connector

# --- Custom styled header function ---
def styled_header(text, emoji=""):
    st.markdown(f"<h1 style='color:#003366;'>{emoji} {text}</h1>", unsafe_allow_html=True)

def styled_subheader(text, emoji=""):
    st.markdown(f"<h3 style='color:#007acc;'><u>{emoji} {text}</u></h3>", unsafe_allow_html=True)

def info_box(text):
    st.info(text)

# --- Part 1: Data preview ---
styled_header("SecureCheck: A Python-SQL Digital Ledger for Police Post Logs", "🚓")
df = pd.read_csv("police.csv")
st.table(df.head(20))

st.write("")  # spacing

# --- Part 2: Prediction logic ---
def predict_stop_outcome(data):
    violation = data.get('violation', '').lower()
    age = data.get('driver_age', 30)
    search_conducted = data.get('search_conducted', False)
    stop_duration = data.get('stop_duration', '').lower()

    # Rule-based logic
    if search_conducted:
        return "Arrest"
    if 'speeding' in violation and age < 25:
        return "Citation"
    if '15' in stop_duration or 'long' in stop_duration:
        return "Warning"
    return "No Action"

def generate_stop_summary(data, predicted_outcome):
    age = data.get('driver_age', 'unknown age')
    gender = 'male' if data.get('driver_gender', 'M').upper() == 'M' else 'female'
    violation = data.get('violation', 'an unknown violation')
    stop_time = data.get('stop_time', 'unknown time')
    search = 'No search was conducted' if not data.get('search_conducted', False) else 'A search was conducted'
    duration = data.get('stop_duration', 'unknown duration')
    drugs = 'not drug-related' if not data.get('drugs_related_stop', False) else 'drug-related'

    summary = (
        f"A **{age}-year-old {gender} driver** was stopped for **{violation}** at **{stop_time}**. "
        f"{search}, and they received a **{predicted_outcome.lower()}**. "
        f"The stop lasted **{duration}** and was **{drugs}**."
    )
    return summary

def prediction_ui():
    styled_subheader("Predict Traffic Stop Outcome", "🛑")
    driver_age = st.number_input("Driver Age", min_value=0, max_value=120, value=30)
    driver_gender = st.selectbox("Driver Gender", options=["M", "F"])
    violation = st.text_input("Violation", "Speeding")
    stop_time = st.text_input("Stop Time (e.g., 2:30 PM)", "2:30 PM")
    search_conducted = st.checkbox("Search Conducted?")
    stop_duration = st.text_input("Stop Duration (e.g., 6-15 minutes)", "6-15 minutes")
    drugs_related_stop = st.checkbox("Drug Related Stop?")

    if st.button("Predict"):
        input_data = {
            'driver_age': driver_age,
            'driver_gender': driver_gender,
            'violation': violation,
            'stop_time': stop_time,
            'search_conducted': search_conducted,
            'stop_duration': stop_duration,
            'drugs_related_stop': drugs_related_stop
        }
        predicted_outcome = predict_stop_outcome(input_data)
        summary = generate_stop_summary(input_data, predicted_outcome)
        st.markdown("### 📋 Prediction Summary:")
        info_box(summary)
    st.write("---")

# --- Part 3: SQL queries and results ---
config = {
    'user': 'root',        # e.g. 'root' or your MySQL user
    'password': 'Egc123',    # your MySQL password
    'host': 'localhost',                   # usually 'localhost'
    'port': 3306,                         # default MySQL port
    'database': 'securecheck',             # database you want to use
    'raise_on_warnings': True
}

def run_query(query):
    cnx = mysql.connector.connect(**config)
    df = pd.read_sql(query, cnx)
    cnx.close()
    return df

def analysis_ui():
    styled_subheader("Traffic Stop Data Analysis Queries", "📊")

    questions = {
        "1. 👶 Driver age group with highest arrest rate": """
            SELECT
              CASE
                WHEN driver_age < 18 THEN '<18'
                WHEN driver_age BETWEEN 18 AND 24 THEN '18-24'
                WHEN driver_age BETWEEN 25 AND 34 THEN '25-34'
                WHEN driver_age BETWEEN 35 AND 44 THEN '35-44'
                WHEN driver_age BETWEEN 45 AND 54 THEN '45-54'
                WHEN driver_age BETWEEN 55 AND 64 THEN '55-64'
                ELSE '65+'
              END AS age_group,
              AVG(is_arrested) AS arrest_rate
            FROM traffic
            GROUP BY age_group
            ORDER BY arrest_rate DESC;
        """,

        "2. 👩🏽‍🤝‍👨🏾 Race and gender combination with highest search rate": """
            SELECT driver_race, driver_gender,
                   AVG(CASE WHEN search_conducted=TRUE THEN 1 ELSE 0 END) AS search_rate
            FROM traffic
            GROUP BY driver_race, driver_gender
            ORDER BY search_rate DESC
            LIMIT 10;
        """,

        "3. 🕒 What time of day sees the most traffic stops?": """
            SELECT HOUR(stop_time) AS hour_of_day, COUNT(*) AS stop_count
            FROM traffic
            GROUP BY hour_of_day
            ORDER BY stop_count DESC;
        """,

        "4. ⏳ Average stop duration for different violations": """
            SELECT violation, 
                   AVG(
                     CASE
                       WHEN stop_duration LIKE '%0-5%' THEN 2.5
                       WHEN stop_duration LIKE '%6-15%' THEN 10.5
                       WHEN stop_duration LIKE '%16-30%' THEN 23
                       WHEN stop_duration LIKE '%31-60%' THEN 45
                       WHEN stop_duration LIKE '%60+%' THEN 60
                       ELSE NULL
                     END
                   ) AS avg_duration_minutes
            FROM traffic
            GROUP BY violation
            ORDER BY avg_duration_minutes DESC;
        """,

        "5. 🌙 Are stops during the night more likely to lead to arrests?": """
            SELECT 
                CASE WHEN HOUR(stop_time) >= 20 OR HOUR(stop_time) < 6 THEN 'Night' ELSE 'Day' END AS time_period,
                AVG(is_arrested) AS arrest_rate
            FROM traffic
            GROUP BY time_period;
        """,

        "6. 🚨 Violations most associated with searches or arrests": """
            SELECT violation, 
                   AVG(search_conducted) AS avg_search,
                   AVG(is_arrested) AS avg_arrest
            FROM traffic
            GROUP BY violation
            ORDER BY avg_search DESC, avg_arrest DESC
            LIMIT 10;
        """,

        "7. 👶 Violations most common among younger drivers (<25)": """
            SELECT violation, COUNT(*) AS count
            FROM traffic
            WHERE driver_age < 25
            GROUP BY violation
            ORDER BY count DESC
            LIMIT 10;
        """,

        "8. ❌ Violations rarely resulting in search or arrest": """
            SELECT violation, 
                   AVG(search_conducted) AS avg_search,
                   AVG(is_arrested) AS avg_arrest
            FROM traffic
            GROUP BY violation
            HAVING avg_search < 0.05 AND avg_arrest < 0.05
            ORDER BY avg_search, avg_arrest;
        """
    }

    selected_question = st.selectbox("Select a question to view results", list(questions.keys()))

    if st.button("Show Results"):
        query = questions[selected_question]
        df = run_query(query)

        if selected_question.startswith("1."):
            st.bar_chart(df.set_index('age_group')['arrest_rate'])
            st.dataframe(df)

        elif selected_question.startswith("2."):
            st.dataframe(df)
            highest = df.iloc[0]
            st.success(f"Highest search rate: **{highest['search_rate']:.2%}** for race-gender: **{highest['driver_race']} - {highest['driver_gender']}**")

        elif selected_question.startswith("3."):
            st.bar_chart(df.set_index('hour_of_day')['stop_count'])

        elif selected_question.startswith("5."):
            st.bar_chart(df.set_index('time_period')['arrest_rate'])

        else:
            st.dataframe(df)

st.write("---")
prediction_ui()
st.write("---")
analysis_ui()
