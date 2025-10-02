import os
import pandas as pd
import numpy as np
from flask import Flask, render_template, request, redirect, url_for, flash, session
import matplotlib.pyplot as plt
import io
import base64
import seaborn as sns

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['UPLOAD_FOLDER'] = 'uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/', methods=['GET', 'POST'])
def summary():
    if request.method == 'POST':
        # Check if file was uploaded
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        
        file = request.files['file']
        
        # If user does not select file
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)
        
        if file and file.filename.endswith('.csv'):
            # Save the file temporarily
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp.csv')
            file.save(filepath)
            
            try:
                # Parse CSV and compute statistics
                df = pd.read_csv(filepath)
                
                # Validate required columns
                required_columns = ['Name', 'Subject', 'Marks']
                if not all(col in df.columns for col in required_columns):
                    flash('CSV must contain columns: Name, Subject, Marks')
                    return redirect(request.url)
                
                # Calculate statistics
                avg_marks = df['Marks'].mean()
                highest_marks = df['Marks'].max()
                lowest_marks = df['Marks'].min()
                
                # Store data in session for analytics page
                session['data'] = df.to_dict('records')
                
                # Generate summary data for display
                summary_data = {
                    'Average Marks': round(avg_marks, 2),
                    'Highest Marks': highest_marks,
                    'Lowest Marks': lowest_marks,
                    'Total Students': df['Name'].nunique(),
                    'Total Subjects': df['Subject'].nunique(),
                }
                
                # Pass data to template
                return render_template('summary.html', summary=summary_data, 
                                      records=df.to_dict('records'))
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}')
                return redirect(request.url)
        else:
            flash('Please upload a CSV file')
            return redirect(request.url)
    
    return render_template('summary.html')

@app.route('/analytics')
def analytics():
    if 'data' not in session:
        flash('Please upload data first')
        return redirect(url_for('summary'))
    
    # Get data from session
    data = pd.DataFrame(session['data'])
    
    # Subject-wise average
    subject_avg = data.groupby('Subject')['Marks'].mean().round(2).reset_index()
    subject_avg = subject_avg.sort_values('Marks', ascending=False)
    
    # Generate grade distribution
    def assign_grade(mark):
        if mark >= 90: return 'A'
        elif mark >= 80: return 'B'
        elif mark >= 70: return 'C'
        elif mark >= 60: return 'D'
        else: return 'F'
    
    data['Grade'] = data['Marks'].apply(assign_grade)
    grade_dist = data['Grade'].value_counts().reset_index()
    grade_dist.columns = ['Grade', 'Count']
    
    # Generate charts
    # Bar chart for subject averages
    plt.figure(figsize=(10, 6))
    sns.barplot(x='Subject', y='Marks', data=subject_avg)
    plt.title('Average Marks by Subject')
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # Save to base64 string
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    subject_chart = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    # Pie chart for grade distribution
    plt.figure(figsize=(8, 8))
    plt.pie(grade_dist['Count'], labels=grade_dist['Grade'], autopct='%1.1f%%', startangle=90)
    plt.axis('equal')
    plt.title('Grade Distribution')
    
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    grade_chart = base64.b64encode(buffer.getvalue()).decode()
    plt.close()
    
    return render_template('analytics.html', 
                          subject_avg=subject_avg.to_dict('records'),
                          grade_dist=grade_dist.to_dict('records'),
                          subject_chart=subject_chart,
                          grade_chart=grade_chart)

if __name__ == '__main__':
    app.run(debug=True)