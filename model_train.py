import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import joblib


np.random.seed(0)
N = 1000
age = np.random.randint(18, 60, N)
weight = np.random.normal(70, 15, N) # kg
height = np.random.normal(170, 10, N) # cm
bmi = weight / ((height/100)**2)
heart_rate = np.random.randint(60, 120, N)
steps = np.random.randint(1000, 20000, N)
calories = (0.03 * steps) + np.random.normal(200,50,N)


labels = []
for i in range(N):
    score = 0
    if bmi[i] < 25 and steps[i] > 7000 and heart_rate[i] < 90:
        score = 2
    elif bmi[i] < 30 and steps[i] > 4000:
        score = 1
    else:
        score = 0
    labels.append(score)


df = pd.DataFrame({
'age': age,
'weight': weight,
'height': height,
'bmi': bmi,
'heart_rate': heart_rate,
'steps_per_day': steps,
'calories_burned': calories,
'label': labels
})


X = df[['age','weight','height','bmi','heart_rate','steps_per_day','calories_burned']]
y = df['label']


pipeline = Pipeline([
('scaler', StandardScaler()),
('clf', RandomForestClassifier(n_estimators=100, random_state=0))
])


pipeline.fit(X, y)
joblib.dump(pipeline, 'model.pkl')
print('Trained model saved to model.pkl')