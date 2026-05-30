from SendEmail import send_email
import base64
from flask import Flask, request, render_template, session
import firebase_admin
import random
from firebase_admin import credentials, firestore
import time
import os
from keras.models import load_model
import numpy as np
from keras.preprocessing.image import load_img

cred = credentials.Certificate("key.json")
firebase_admin.initialize_app(cred)
app = Flask(__name__)
app.secret_key = "MySecretKey@123"
UPLOAD_FOLDER = 'static/uploads/'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = set(['png', 'jpg', 'jpeg', 'gif'])

@app.route('/userforgotpassword', methods=['POST','GET'])
def userforgotpassword():
    try:
        msg=""
        if(request.method=="POST"):
            uname = request.form['uname']            
            db = firestore.client()
            dbref = db.collection('newuser')
            userdata = dbref.get()
            data = []
            for doc in userdata:
                print(doc.to_dict())
                print(f'{doc.id} => {doc.to_dict()}')
                data.append(doc.to_dict())
            flag = False
            for temp in data:
                if uname == temp['UserName']:                
                    session['emailid'] = temp['EmailId']
                    emailid=temp['EmailId']
                    session['userid'] = temp['id']
                    session['username'] = temp['FirstName'] + " " + temp['LastName']
                    flag = True
                    break
            if (flag):
                return render_template("usersendotppage.html", emailid=emailid)
            else:
                msg = "UserName is Invalid"
        return render_template("userforgotpassword.html", msg=msg)
    except Exception as e:
        return str(e)

@app.route('/usersendotppage', methods=['POST','GET'])
def usersendotppage():
    try:
        msg=""
        if(request.method=="POST"):
            otp = str(random.randint(1000,9999))
            session["otp"]=otp
            toemail = request.form["email"]
            body = "OTP to change the password : " + otp
            subject = "Change Password"
            receipients = [toemail]
            send_email(subject, body, receipients)
            return render_template("userenterotppage.html", msg=msg)    
        return render_template("userforgotpassword.html", msg=msg)
    except Exception as e:
        return str(e)

@app.route('/userenterotppage', methods=['POST','GET'])
def userenterotppage():
    try:
        msg=""
        if(request.method=="POST"):
            storedotp = session["otp"]
            enteredotp = request.form["otp"]
            flag=False
            if(str(storedotp)==str(enteredotp)):
                flag=True
            if(flag):
                return render_template("userchangepasswordpage.html", msg=msg)
            else:
                msg="OTP is not matching"
        return render_template("userenterotppage.html", msg=msg)
    except Exception as e:
        return str(e)

@app.route('/userchangepasswordpage', methods=['POST','GET'])
def userchangepasswordpage():
    try:
        msg=""
        if(request.method=="POST"):
            userid = session['userid']
            pwd = request.form["pwd"]
            cpwd = request.form["cpwd"]            
            if(pwd==cpwd):            
                db = firestore.client()
                data_ref = db.collection(u'newuser').document(userid)
                encode = base64.b64encode(pwd.encode("utf-8"))
                data_ref.update({u'Password': encode})
                return render_template("userlogin.html", msg=msg)        
            else:
                msg="Password & Confirm Password are not Matching"
        return render_template("userchangepasswordpage.html", msg=msg)
    except Exception as e:
        return str(e)

@app.route('/usercheckpredict', methods=['GET','POST'])
def usercheckpredict():
    msg, filename="",""
    try:
        if request.method == 'POST':
            file = request.files['file']
            id=str(round(time.time()))
            filename="File"+id+".jpg"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            model_path='model_saved4.h5'
            model = load_model(model_path)
            image_size = (256, 256)
            img_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image = load_img(img_path, target_size=image_size)
            img = np.array(image)
            img = img / 255.0
            img = img.reshape(1,256,256,3)
            label = model.predict(img)
            score=label[0][0]
            msg=f"This image is {100 * (1 - score):.2f}% caries and {100 * score:.2f}% no-caries."
            carries = f"{100 * (1 - score):.2f}%"
            nocarries = f"{100 * score:.2f}%"
            userid = session['userid']
            json = {'id': id, 'UserId':userid,
                        'Carries': carries, 'NoCarries': nocarries,
                        'FileName':filename,
                        'Message':msg}
            db = firestore.client()
            db_ref = db.collection('newreport')
            db_ref.document(id).set(json)            
        return render_template("usercheckpredict.html", msg=msg, filename=filename)
    except Exception as e:
        return str(e)

@app.route('/customerviewreports', methods=['POST','GET'])
def customerviewreports():
    try:
        db = firestore.client()
        data_ref = db.collection('newreport')
        newdata = data_ref.get()
        id = int(session['userid'])
        print('UserId : ', id)
        data = []
        for doc in newdata:
            temp = doc.to_dict()
            print("Temp : ", temp)
            if (int(temp['UserId']) == id):
                data.append(doc.to_dict())
        return render_template("customerviewreports.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/')
@app.route('/index')
def index():
    try:
        return render_template("index.html")
    except Exception as e:
        return str(e)

@app.route('/usermainpage')
def usermainpage():
    try:
        return render_template("usermainpage.html")
    except Exception as e:
        return str(e)

@app.route('/logout')
def logoutpage():
    try:
        session['id']=None
        return render_template("index.html")
    except Exception as e:
        return str(e)

@app.route('/about')
def aboutpage():
    try:
        return render_template("about.html")
    except Exception as e:
        return str(e)

@app.route('/services')
def servicespage():
    try:
        return render_template("services.html")
    except Exception as e:
        return str(e)

@app.route('/gallery')
def gallerypage():
    try:
        return render_template("gallery.html")
    except Exception as e:
        return str(e)

@app.route('/adminlogin', methods=['GET','POST'])
def adminloginpage():
    msg=""
    if request.method == 'POST':
        uname = request.form['uname'].lower()
        pwd = request.form['pwd'].lower()
        print("Uname : ", uname, " Pwd : ", pwd)
        if uname == "admin" and pwd == "admin":
            return render_template("adminmainpage.html")
        else:
            msg = "UserName/Password is Invalid"
    return render_template("adminlogin.html", msg=msg)

@app.route('/userlogin', methods=['GET','POST'])
def userlogin():
    msg=""
    if request.method == 'POST':
        uname = request.form['uname']
        pwd = request.form['pwd']
        db = firestore.client()
        dbref = db.collection('newuser')
        userdata = dbref.get()
        data = []
        for doc in userdata:
            print(doc.to_dict())
            print(f'{doc.id} => {doc.to_dict()}')
            data.append(doc.to_dict())
        flag = False
        for temp in data:
            print("Pwd : ", temp['Password'])
            #decMessage = fernet.decrypt(temp['Password']).decode()
            decode = base64.b64decode(temp['Password']).decode("utf-8")
            if uname == temp['UserName'] and pwd == decode:
                session['userid'] = temp['id']
                flag = True
                break
        if (flag):
            return render_template("usermainpage.html")
        else:
            msg = "UserName/Password is Invalid"
    return render_template("userlogin.html", msg=msg)

@app.route('/userviewprofile', methods=['GET','POST'])
def customerviewprofile():
    try:
        id=session['userid']
        db = firestore.client()
        dbref = db.collection('newuser')
        data = dbref.document(id).get().to_dict()
        print("User Data ", data)
        return render_template("userviewprofile.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/adminviewfullreport', methods=['GET','POST'])
def adminviewfullreport():
    try:
        id=request.args['id']
        db = firestore.client()
        dbref = db.collection('newreport')
        data = dbref.document(id).get().to_dict()
        print("Report Data ", data)
        return render_template("adminviewfullreport.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/customerviewfullreport', methods=['GET','POST'])
def customerviewfullreport():
    try:
        id=request.args['id']
        db = firestore.client()
        dbref = db.collection('newreport')
        data = dbref.document(id).get().to_dict()
        print("Report Data ", data)
        return render_template("customerviewfullreport.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/newuser', methods=['POST','GET'])
def newuser():
    try:
        msg=""
        print("Add New User page")
        if request.method == 'POST':
            fname = request.form['fname']
            lname = request.form['lname']
            uname = request.form['uname']
            pwd = request.form['pwd']
            email = request.form['email']
            phnum = request.form['phnum']
            address = request.form['address']
            id = str(round(time.time()))
            #encMessage = fernet.encrypt(pwd.encode())
            
            db = firestore.client()
            dbref = db.collection('newuser')
            userdata = dbref.get()
            is_present=False
            for doc in userdata:
                temp=doc.to_dict()                
                if(temp['UserName']==uname or temp['PhoneNumber']==phnum or temp['EmailId']==email):
                    is_present=True
                    break            
            if(not is_present):
                encode = base64.b64encode(pwd.encode("utf-8"))
                #print("str-byte : ", encode)
                json = {'id': id,
                        'FirstName': fname, 'LastName': lname,
                        'UserName': uname, 'Password': encode,
                        'EmailId': email, 'PhoneNumber': phnum,
                        'Address': address}
                db = firestore.client()
                newuser_ref = db.collection('newuser')
                newuser_ref.document(id).set(json)
                print("User User Success")
                msg = "New User Inserted Success"
            else:
                msg = "UserName/Emailid/PhoneNumber already exists"
        return render_template("newuser.html", msg=msg)
    except Exception as e:
        return str(e)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/contact', methods=['POST','GET'])
def contactpage():
    try:
        msg=""
        if request.method == 'POST':
            cname = str(request.form['cname'])# + " " + str(request.form['lname'])
            subject = request.form['subject']
            message = request.form['message']
            email = request.form['email']
            id = str(random.randint(1000, 9999))
            json = {'id': id,
                    'ContactName': cname, 'Subject': subject,
                    'Message': message,
                    'EmailId': email}
            db = firestore.client()
            newdb_ref = db.collection('newcontact')
            id = json['id']
            newdb_ref.document(id).set(json)
            body = "Thank you for contacting us, " + str(cname) + " We will keep in touch with in 24 Hrs"
            receipients = [email]
            send_email(subject,body,recipients=receipients)
            msg = "New Contact Added Success"
        return render_template("contact.html", msg=msg)
    except Exception as e:
        return str(e)

@app.route('/adminviewusers', methods=['POST','GET'])
def adminviewusers():
    try:
        db = firestore.client()
        newdata_ref = db.collection('newuser')
        newdata = newdata_ref.get()
        data=[]
        for doc in newdata:
            data.append(doc.to_dict())
        print("Users Data " , data)
        return render_template("adminviewusers.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/adminviewcontacts', methods=['POST','GET'])
def adminviewcontacts():
    try:
        db = firestore.client()
        newdata_ref = db.collection('newcontact')
        newdata = newdata_ref.get()
        data=[]
        for doc in newdata:
            data.append(doc.to_dict())
        print("Contact Data " , data)
        return render_template("adminviewcontacts.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/userviewreports', methods=['POST','GET'])
def userviewreports():
    try:
        userid=session['userid']
        db = firestore.client()
        newdata_ref = db.collection('newreport')
        newdata = newdata_ref.get()
        data=[]
        for doc in newdata:
            temp=doc.to_dict()
            if(temp['UserId']==userid):
                data.append(doc.to_dict())
        print("Report Data " , data)
        return render_template("userviewreports.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/adminviewreports', methods=['POST','GET'])
def adminviewreports():
    try:
        db = firestore.client()
        newdata_ref = db.collection('newreport')
        newdata = newdata_ref.get()
        data=[]
        for doc in newdata:
            data.append(doc.to_dict())
        print("Report Data " , data)
        return render_template("adminviewreports.html", data=data)
    except Exception as e:
        return str(e)

@app.route('/adminmainpage')
def adminmainpage():
    try:
        return render_template("adminmainpage.html")
    except Exception as e:
        return str(e)

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    app.debug = True
    app.run()