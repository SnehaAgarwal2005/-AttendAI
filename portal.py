import csv, io
from flask import Blueprint, render_template, request, Response
from flask_login import current_user
from security import roles_required
import db
portal=Blueprint('portal',__name__)
@portal.get('/reports')
@roles_required('admin','faculty','student')
def reports():
    where=[]; args=[]
    if current_user.role=='faculty': where.append('c.faculty_id=?'); args.append(current_user.id)
    if current_user.role=='student': where.append('e.student_id=?'); args.append(current_user.id)
    course=request.args.get('course','',type=str)
    if course: where.append('c.code=?'); args.append(course)
    sql='''SELECT c.code,c.name AS course,a.name AS student,a.email, COUNT(s.id) AS total,COUNT(t.id) AS present FROM enrollments e JOIN accounts a ON a.id=e.student_id JOIN courses c ON c.id=e.course_id LEFT JOIN class_sessions s ON s.course_id=c.id AND s.status='closed' AND s.started_at>=replace(e.enrolled_at,' ','T') LEFT JOIN subject_attendance t ON t.session_id=s.id AND t.student_id=e.student_id'''
    if where: sql+=' WHERE '+' AND '.join(where)
    sql+=' GROUP BY e.id ORDER BY c.code,a.name'
    with db.connect() as con: rows=[dict(r) for r in con.execute(sql,args)]
    for r in rows:
        r['percent']=round(100*r['present']/r['total'],1) if r['total'] else None
        r['source']='Synthetic demo' if r['email'].endswith('@demo.invalid') else 'Local records'
    if request.args.get('format')=='csv':
        out=io.StringIO(); w=csv.writer(out); w.writerow(['Course','Student','Present','Total','Percentage','Source'])
        def safe(v): return "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v
        for r in rows: w.writerow([safe(r[k]) for k in ('code','student','present','total','percent','source')])
        return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=attendance-report.csv'})
    return render_template('dashboard/reports.html',rows=rows,course=course)
