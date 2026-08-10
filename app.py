from flask import Flask, render_template,request,redirect,url_for,session,flash,make_response
from flask_mail import Mail,Message
import bcrypt
import mysql.connector
import random
import os
from werkzeug.utils import secure_filename
import razorpay
from xhtml2pdf import pisa
from io import BytesIO

client=razorpay.Client(auth=("rzp_test_TMpxr6gjKXEPJ7","TKCqs6iHnwqkTDpITWE0wzJ0"))

UPLOAD_FOLDER="static/images"
PROFILE_FOLDER='static/profile_images'

app=Flask(__name__)
app.config["UPLOAD_FOLDER"]=UPLOAD_FOLDER
app.secret_key="secretkey"

app.config["PROFILE_FOLDER"]=PROFILE_FOLDER
os.makedirs(app.config["PROFILE_FOLDER"],exist_ok=True)

app.config["MAIL_SERVER"]="smtp.gmail.com"
app.config["MAIL_PORT"]=587
app.config["MAIL_USE_TLS"]=True
app.config["MAIL_USERNAME"]="anushadarapureddi3@gmail.com"
app.config["MAIL_PASSWORD"]="zwni haud edai vzcp"
mail=Mail(app)

connection=mysql.connector.connect(
    host="localhost",
    user="root",
    password="Anusha@2212",
    database="ecommerce"
)
cursor=connection.cursor()
@app.route('/admin_signup',methods=["GET","POST"])
def admin_signup():
    if request.method=="POST":
        name=request.form["name"]
        email=request.form["email"]
        password=request.form["password"]
        
        hashed_password=bcrypt.hashpw(password.encode("utf-8"),
            bcrypt.gensalt()).decode("utf-8")
        
        cursor.execute(
            "select * from only_admin where email=%s",(email,)
        )
        admin=cursor.fetchone()
        if admin:
            flash("Email already registered")
            return redirect(url_for("admin_signup"))
        otp=random.randint(1000,9999)
        print(otp)
        session["otp"]=otp
        session["name"]=name
        session["email"]=email
        session["password"]=hashed_password

        msg=Message(
            subject="OTP Verifcation",
            sender=app.config["MAIL_USERNAME"],
            recipients=[email]
        )
        msg.body=f"Your otp is {otp}"
        flash("otp sent succesfully")
        return redirect(url_for("verify_otp"))
    return render_template("admin_signup.html")

@app.route("/verify_otp",methods=["GET","POST"])
def verify_otp():
    if request.method=="POST":
        entered_otp=request.form["otp"]
        if entered_otp==str(session["otp"]):
            cursor.execute(
                """
                 insert into only_admin(name,email,password) values(%s,%s,%s)
                """,
                (session["name"],session["email"],session["password"])
                
            )
            connection.commit()
            session.pop("otp")
            return redirect(url_for("admin_login"))
        else:
            flash("invalid otp")
    return render_template("verify_otp.html")


@app.route('/admin_login',methods=["GET","POST"])
def admin_login():
    if request.method=="POST":
        email=request.form["email"]
        password=request.form["password"]
        
        cursor.execute("select *from only_admin where email=%s",(email,))
        admin=cursor.fetchone()
        if admin:
            stored_password=admin[3]
            if bcrypt.checkpw(password.encode("utf-8"),stored_password.encode("utf-8")):
                session["id"]=admin[0]
                session["name"]=admin[1]
                session["email"]=admin[2]
                
                flash("Login successful")
                return redirect(url_for("admin_dashboard"))
            else:
                flash("invalid password")
    return render_template("admin_login.html")
    
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'id' not in session:
        flash("pls login first")
        return redirect(url_for("admin_login"))
    cursor.execute(
        'select * from only_admin where id=%s',
        (session['id'],)
        
    )
    admin=cursor.fetchone()
    
    return render_template("admin_dashboard.html",admin=admin)
@app.route('/update_profile',methods=['GET','POST'])
def update_profile():
    if 'id' not in session:
        flash('please login first')
        return redirect(url_for('admin_login'))
    cursor.execute(
        'select * from only_admin where id=%s',(session['id'],)
    )

    admin=cursor.fetchone()
    if request.method=="POST":
        name=request.form["name"]
        email=request.form["email"]
        image=request.files["image"]
        filename=admin[4]
        
        if image and image.filename!='':
            filename=secure_filename(image.filename)
            image.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )        
        cursor.execute(
            """update only_admin set name=%s,email=%s,profile_image=%s where id=%s""",
            (name,email,filename,session['id'])
        )
        connection.commit()
        session['name']=name
        session['email']=email
        flash("profile updated successfully")
        return redirect(url_for('admin_dashboard'))
    return render_template('update_profile.html',admin=admin)


        
@app.route('/add_item',methods=["GET","POST"])
def add_item():
    if 'id' not in session:
        return redirect(url_for("admin_login"))
    if request.method=="POST":
        name=request.form["name"]
        description=request.form["description"]
        price=request.form["price"]
        image=request.files["image"]
        
        filename=secure_filename(image.filename)
        image.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )    
        cursor.execute(
            """
            insert into products(name,description,price,image)
            values (%s,%s,%s,%s)
           """,
           (
               name,description,price,filename
           )
        )
        connection.commit()
        flash("product added successfully")
        return redirect(url_for("admin_dashboard"))
    return render_template("add_item.html")
    
@app.route('/view_items')
def view_items():
    if 'id' not in session:
        return redirect(url_for("admin_login"))
    cursor.execute("select *from products")
    products=cursor.fetchall()
    return render_template("view_items.html",products=products)

@app.route('/view_item/<int:pid>')
def view_item(pid):
    if 'id' not in session:
        return redirect(url_for('admin_login'))
    cursor.execute('select * from products where id=%s',(pid,))
    product=cursor.fetchone()
    return render_template("view_item.html",product=product)
    

@app.route('/update_item/<int:pid>',methods=['GET','POST'])
def update_item(pid):
    if 'id' not in session:
        return redirect(url_for('admin_login'))
    cursor.execute(
        'select * from products where id=%s',(pid,)
    )
    product=cursor.fetchone()
    if request.method=='POST':
        name=request.form['name']
        description=request.form['description']
        price=request.form['price']
        category=request.form['category']
        image=request.files['image']
        filename=product[4]
        if image and image.filename!='':
            filename=secure_filename(image.filename)
            image.save(
                os.path.join(app.config['UPLOAD_FOLDER'],filename)
            )
        cursor.execute(
                """
             update products set name=%s,description=%s,price=%s,category=%s,image=%s 
             where id=%s
            """,
            (name,description,price,category,filename,pid)
                       
            )
        connection.commit()
        flash('product updated succesfully')
        return redirect(url_for("view_items"))
    return render_template('update_item.html',product=product)

@app.route('/delete_item/<int:pid>')
def delete_item(pid):
    if 'id' not in session:
        return redirect(url_for('admin_login'))
    cursor.execute(
        'select image from products where id=%s',(pid,)
    )
    image=cursor.fetchone()
    if image:
        image_path=os.path.join(
            app.config['UPLOAD_FOLDER'],image[0]
        )
        if os.path.exists(image.path):
            os.remove(image_path)
    cursor.execute('delete from products where id=%s',(pid,))
    connection.commit()
    flash('product deleted succesfully')
    return redirect(url_for('view_items'))

@app.route('/search_items')
def search_items():
    keyword=request.args.get('keyword')
    
    cursor.execute('select * from products where name like %s',('%'+keyword+'%',))
    products=cursor.fetchall()
    return render_template('view_items.html',products=products)


@app.route('/filter_category')
def filter_category():
    category=request.args.get('category')
    if not category:
        cursor.execute('select * from products')
        
    else:
        cursor.execute('select * from products where category=%s',(category,))
    products=cursor.fetchall()
    return render_template('view_items.html',products=products)

    
@app.route('/logout')
def logout():
    session.clear()
    flash("login succesfull")
    return redirect(url_for('admin_login'))


@app.route('/user_dashboard')
def user_dashboard():
    cursor.execute(
        'select * from products'
    )
    products=cursor.fetchall()
    return render_template('user_dashboard.html',products=products)

@app.route('/product_description/<int:pid>')
def product_description(pid):
    cursor.execute('select * from products where id=%s',(pid,))
    product=cursor.fetchone()
    return render_template('product_description.html',product=product)

@app.route('/user_search')
def user_search():
    keyword=request.args.get('keyword')
    cursor.execute('select * from products where name like %s',('%'+keyword+'%',))
    products=cursor.fetchall()
    return render_template('user_dashboard.html',products=products)

@app.route('/user_category')
def user_category():
    category=request.args.get('category')
    if category=="":
        cursor.execute('select * from products ')
    else:
        cursor.execute('select * from products where category=%s',(category,))
        
    products=cursor.fetchall()
    return render_template('user_dashboard.html',products=products)


@app.route('/add_to_cart/<int:pid>')
def add_to_cart(pid):
    cursor.execute('select * from products where id=%s',(pid,))
    product=cursor.fetchone()
    if product is None:
        flash('product not found!')
        return redirect(url_for('user_dashboard'))
    if 'cart' not in session:
        session['cart']={}
    cart=session['cart']
    pid=str(pid)
    if pid in cart:
        cart[pid]['quantity']+=1
    else:
        cart[pid]={
            'id':product[0],
            'name':product[1],
            'description':product[2],
            'price':float(product[3]),
            'image':product[4],
            'category':product[5],
            'quantity':1
        }
    session['cart']=cart
    session.modified=True

    flash('product added to cart')
    return redirect(url_for('user_dashboard'))
    
@app.route('/view_cart')
def view_cart():
    cart=session.get('cart',{})
    total=0
    for item in cart.values():
        total+=float(item['price'])*int(item['quantity'])
    return render_template('view_cart.html',cart=cart,total=total)
        
        
@app.route('/remove_item/<pid>')
def remove_item(pid):
    cart=session.get('cart',{})
    if pid in cart:
        cart.pop(pid)
        session['cart']=cart
        flash('item removed')
        return redirect(url_for('view_cart'))
    

@app.route('/increase_quantity/<pid>')
def increase_quantity(pid):
    cart=session.get('cart',{})
    if pid in cart:
        cart[pid]['quantity']+=1
    session['cart']=cart
    return redirect(url_for('view_cart'))

@app.route('/decrease_quantity/<pid>')
def decrease_quantity(pid):
    cart=session.get('cart',{})
    if pid in cart:
        cart[pid]['quantity']-=1
        if cart[pid]['quantity']==0:
            cart.pop(pid)
    session['cart']=cart
    return redirect(url_for('view_cart'))



@app.route('/checkout',methods=['GET','POST'])
def checkout():
    if request.method=='POST':
        session['customer']={
            'name':request.form['name'],
            'email':request.form['email'],
            'phone':request.form['phone'],
            'address':request.form['address']
        }
        cart=session.get('cart',{})
        total=0
        for item in cart.values():
            total+=float(item['price'])*int(item['quantity'])
        
        razorpay_order=client.order.create({
            'amount':int(total*100),
            'currency':'INR',
            'payment_capture':1
            })
        session['razorpay_order_id']=razorpay_order['id']
        session['total']=total
        return render_template(
            "payment.html",
            order=razorpay_order,
            
            razorpay_key="rzp_test_TMpxr6gjKXEPJ7",
            total=total
        )
    return render_template('checkout.html')

    
    
@app.route('/verify_payment',methods=['POST'])
def verify_payment():
    payment_id=request.form['razorpay_payment_id']
    razor_order_id=request.form['razorpay_order_id']
    signature=request.form['razorpay_signature']
    params={
        'razorpay_order_id':razor_order_id,
        'razorpay_payment_id':payment_id,
        'razorpay_signature':signature
    }
    client.utility.verify_payment_signature(params)
    customer=session['customer']
    cart=session['cart']
    total=session['total']
    cursor.execute("""
                   insert into orders (customer_name,customer_email,customer_phone,customer_address,total_amount)
                   values(%s,%s,%s,%s,%s)
                   """,(
                       customer['name'],
                       customer['email'],
                       customer['phone'],
                       customer['address'],
                       total                
        ))
    connection.commit()
    order_id=cursor.lastrowid
    for item in cart.values():
        subtotal=item['price']*item['quantity']
        cursor.execute("""
                       insert into order_items (order_id,product_id,product_name,quantity,price,subtotal)
                       values (%s,%s,%s,%s,%s,%s)
                       """,(
                           order_id,
                            item['id'],
                            item['name'],
                            item['quantity'],
                            item['price'],
                            subtotal
                            ))
        cursor.execute("""
                       insert into payments (razorpay_order_id,razorpay_payment_id,razorpay_signature,amount,payment_status)
                       values (%s,%s,%s,%s,%s)
                       """,(razor_order_id,
                            payment_id,
                            signature,
                            total,
                            "Success"
                            )
                       )
        connection.commit()
        session.pop('cart',None)
        session.pop('customer',None)
        session.pop('total',None)
        return redirect(url_for('invoice',order_id=order_id))
    
@app.route('/invoice/<int:order_id>')
def invoice(order_id):
    cursor.execute("select * from orders where id=%s",(order_id,))
    order=cursor.fetchone()
    print("ORDER=",order)
    cursor.execute("select * from order_items where order_id=%s",(order_id,))
    items=cursor.fetchall()
    print("ITEMS=",items)
    return render_template('invoice.html',order=order,items=items)

@app.route('/download_invoice/<int:order_id>')
def download_invoice(order_id):
    cursor.execute("SELECT * FROM orders WHERE id=%s", (order_id,))
    order = cursor.fetchone()
    cursor.execute("SELECT * FROM order_items WHERE order_id=%s", (order_id,))
    items = cursor.fetchall()
    html = render_template(
        "invoice.html",
        order=order,
        items=items
    )
    pdf=BytesIO()
    pisa.CreatePDF(html,dest=pdf)
    response=make_response(pdf.getvalue())
    response.headers['Content-Type']='application/pdf'
    response.headers['Content-Disposition']=f"attachment;filename=invoice_{order_id}.pdf"
    return response
    
@app.route('/order_history',methods=['GET','POST'])
def order_history():
    orders=[]
    if request.method=='POST':
        email=request.form['email']
        cursor.execute("""
                       select * from orders where customer_email=%s order by order_date desc
                       """,(email,))
        orders=cursor.fetchall()
    return render_template('order_history.html',orders=orders)


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"),404

@app.errorhandler(500)
def internal_server_error(error):
    return render_template("500.html"),500

if __name__=="__main__":
    app.run(debug=True,port=8000)
    
    
    