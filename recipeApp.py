import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
from tkcalendar import DateEntry
from PIL import Image, ImageTk
from datetime import datetime, timedelta
import os

MEALS = ["Breakfast", "Lunch", "Dinner"]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FOOD_DIR = os.path.join(BASE_DIR, "food_pictures")


# ===================== DATA =====================
# ===================== USERS =====================

class User:
    def __init__(self, username):
        self.username = username
        self.role = "user"

class Admin(User):
    def __init__(self, username):
        super().__init__(username)
        self.role = "admin"

class Ingredient:
    def __init__(self, name, qty, cal, unit):
        self.name = name
        self.quantity = qty
        self.calories = cal
        self.unit = unit

class Recipe:
    def __init__(self, name, ingredients, instructions, dish_type,
                 time, servings, creator, image=None):
        self.name = name
        self.ingredients = ingredients
        self.instructions = instructions
        self.dish_type = dish_type
        self.time = time
        self.servings = servings
        self.creator = creator
        self.image_path = image
        self.calories = sum(i.calories for i in ingredients)

# ===================== APP LOGIC =====================


class RecipeApp:
    def __init__(self):
        self.current_user = None
        self.recipe_list = []


        self.ingredients_file = "ingredients.txt"

        self.base_ingredients = {
            "flour": Ingredient("flour", 1, 455, "cups"),
            "water": Ingredient("water", 1, 0, "cups"),
            "yeast": Ingredient("yeast", 1, 21, "tsp")
        }

        self.load_ingredients()

        self.schedules = {}      # user → week → date → meal → [recipe names]
        self.shopping = {}       # user → week → ingredient → checked

        self.load_recipes()
        self.load_schedules()
        self.load_shopping()

    # ---------- USERS ----------
    def login(self, u, p):
        try:
            with open("users.txt") as f:
                for line in f:
                    U, P, R = line.strip().split(",")
                    if U == u and P == p:
                        if R == "admin":
                            self.current_user = Admin(U)
                        else:
                            self.current_user = User(U)
                        return True
        except FileNotFoundError:
            pass
        return False


    def register(self, u, p, role="user"):
        if os.path.exists("users.txt"):
            with open("users.txt") as f:
                if any(line.split(",")[0] == u for line in f):
                    return False

        with open("users.txt", "a") as f:
            f.write(f"{u},{p},{role}\n")

        if role == "admin":
            self.current_user = Admin(u)
        else:
            self.current_user = User(u)

        return True
    # ---------- RECIPES ----------
    def save_recipes(self):
        with open("recipes.txt", "w", encoding="utf-8") as f:
            for r in self.recipe_list:
                ing = ",".join(f"{i.name}:{i.quantity}" for i in r.ingredients)
                f.write(
                    f"{r.name}|{r.creator}|{r.dish_type}|{r.time}|"
                    f"{r.servings}|{r.image_path}|{r.instructions}|{ing}\n"
                )

    def load_recipes(self):
        if not os.path.exists("recipes.txt"):
            return
        with open("recipes.txt", encoding="utf-8") as f:
            for line in f:
                n,c,t,ti,s,img,ins,ing = line.strip().split("|")
                ingredients=[]
                for p in ing.split(","):
                    name,q=p.split(":")
                    b=self.base_ingredients[name]
                    ingredients.append(
                        Ingredient(name,float(q),b.calories*float(q),b.unit)
                    )
                self.recipe_list.append(
                    Recipe(n,ingredients,ins,t,int(ti),int(s),c,img)
                )
    def save_ingredients(self):
        with open(self.ingredients_file, "w", encoding="utf-8") as f:
            for ing in self.base_ingredients.values():
                f.write(f"{ing.name}|{ing.calories}|{ing.unit}\n")


    def load_ingredients(self):
        if not os.path.exists(self.ingredients_file):
            self.save_ingredients()
            return

        with open(self.ingredients_file, "r", encoding="utf-8") as f:
            for line in f:
                name, cal, unit = line.strip().split("|")
                self.base_ingredients[name] = Ingredient(
                    name, 1, float(cal), unit
                )
    # ---------- SCHEDULE ----------
    def init_week(self, user, week):
        self.schedules.setdefault(user, {})
        if week not in self.schedules[user]:
            self.schedules[user][week] = {}
            start = datetime.fromisoformat(week)
            for i in range(7):
                d = (start + timedelta(days=i)).date().isoformat()
                self.schedules[user][week][d] = {m: [] for m in MEALS}

    def save_schedules(self):
        with open("schedules.txt", "w") as f:
            for u in self.schedules:
                for w in self.schedules[u]:
                    for d in self.schedules[u][w]:
                        for m in MEALS:
                            for r in self.schedules[u][w][d][m]:
                                f.write(f"{u}|{w}|{d}|{m}|{r}\n")

    def load_schedules(self):
        if not os.path.exists("schedules.txt"):
            return
        with open("schedules.txt") as f:
            for line in f:
                u,w,d,m,r = line.strip().split("|")
                self.init_week(u,w)
                self.schedules[u][w][d][m].append(r)

    # ---------- SHOPPING ----------
    def save_shopping(self):
        with open("shopping.txt", "w") as f:
            for u in self.shopping:
                for w in self.shopping[u]:
                    for ing, chk in self.shopping[u][w].items():
                        f.write(f"{u}|{w}|{ing}|{chk}\n")

    def load_shopping(self):
        if not os.path.exists("shopping.txt"):
            return
        with open("shopping.txt") as f:
            for line in f:
                u,w,i,c = line.strip().split("|")
                self.shopping.setdefault(u, {}).setdefault(w, {})[i] = (c=="True")

# ===================== GUI =====================

class RecipeGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Recipe App by Iliya Harati")
        self.app = RecipeApp()
        self.login()

    def clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    # ---------- LOGIN ----------
    def login(self):
        self.clear()
        tk.Label(self.root,text="Recipe App",font=("Arial",18)).pack(pady=10)
        u=tk.Entry(self.root); p=tk.Entry(self.root,show="*")
        tk.Label(self.root,text="Username").pack(); u.pack()
        tk.Label(self.root,text="Password").pack(); p.pack()
        tk.Button(self.root,text="Login",
                  command=lambda:self.do_login(u.get(),p.get())).pack()
        tk.Button(self.root,text="Register",
                  command=lambda:self.do_register(u.get(),p.get())).pack()

    def do_login(self,u,p):
        if self.app.login(u,p): self.menu()
        else: messagebox.showerror("Error","Invalid login")

    def do_register(self,u,p):
        if not u.strip():
            messagebox.showerror("Error", "Username cannot be empty")
            return

        if len(p) < 8:
            messagebox.showerror(
                "Error",
                "Password must be at least 8 characters long"
            )
            return

        if self.app.register(u, p):
            self.menu()
        else:
            messagebox.showerror("Error", "User already exists")

    # ---------- MENU ----------
    def menu(self):
        self.clear()
        tk.Label(self.root,text=f"Welcome {self.app.current_user.username}",
                 font=("Arial",14)).pack(pady=10)
        buttons = [
            ("Add Recipe", self.add_recipe),
            ("View Recipes", self.view_recipes),
            ("My Recipes", lambda: self.view_recipes(True)),
            ("Add Ingredient",self.add_base_ingredient),
            ("Weekly Schedule", self.schedule_page),
            ("Shopping List", self.shopping_page),
        ]

        # If admin, add extra page
        if isinstance(self.app.current_user, Admin):
            buttons.append(("Manage Users", self.manage_users))

        buttons.append(("Logout", self.login))

        for text, cmd in buttons:
            tk.Button(self.root,text=text,width=30,command=cmd).pack(pady=3)

    # ---------- ADD / VIEW RECIPES ----------
    def add_recipe(self):
        items=[]
        while True:
            ing=simpledialog.askstring("Ingredient","Add Ingredient (cancel to finish)")
            if not ing: break
            if ing.lower() not in self.app.base_ingredients:
                messagebox.showerror("Error","Ingredient not found"); continue
            unit = self.app.base_ingredients[ing].unit
            qty = float(
                simpledialog.askstring(
                    "Quantity",
                    f"Amount ({unit}) for {ing}"
                )
            )

            items.append((ing,qty))

        img_path = filedialog.askopenfilename(initialdir=FOOD_DIR,
            filetypes=[("Images","*.png *.jpg *.jpeg *.jfif")]
        )

        if img_path:
            try:
                img_path = os.path.relpath(img_path, BASE_DIR)
            except ValueError:
                pass
                
        r=Recipe(
            simpledialog.askstring("Name","Recipe name"),
            [Ingredient(n,q,self.app.base_ingredients[n].calories*q,
                        self.app.base_ingredients[n].unit) for n,q in items],
            simpledialog.askstring("Instructions","Instructions"),
            simpledialog.askstring("Type","Dish type"),
            int(simpledialog.askstring("Time","Minutes")),
            int(simpledialog.askstring("Servings","Servings")),
            self.app.current_user.username,
            img_path
        )
        self.app.recipe_list.append(r)
        self.app.save_recipes()

    def view_recipes(self, my=False):
        win=tk.Toplevel()
        search=tk.Entry(win); search.pack(fill="x")
        container = tk.Frame(win)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container)
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=frame, anchor="nw")

        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        frame.bind("<Configure>", on_configure)
        def refresh():
            for w in frame.winfo_children(): w.destroy()
            q=search.get().lower()
            for r in self.app.recipe_list:
                if my and r.creator!=self.app.current_user.username: continue
                text=r.name.lower()+" "+" ".join(i.name for i in r.ingredients)
                if q and q not in text: continue
                box=tk.LabelFrame(frame,text=f"{r.name} | {r.dish_type}")
                box.pack(fill="x",pady=3)
                tk.Label(box, text=f"By: {r.creator}").pack(anchor="w")
                tk.Label(box,text=f"{r.calories} cal | serves {r.servings}").pack(anchor="w")
                tk.Label(
                            box,
                            text="Ingredients:",
                            font=("Arial", 9, "bold")
                        ).pack(anchor="w", pady=(4,0))

                for ing in r.ingredients:
                    tk.Label(
                        box,
                        text=f"• {ing.name}: {ing.quantity} {ing.unit}"
                    ).pack(anchor="w")

                if r.image_path:
                    full_path = os.path.join(BASE_DIR, r.image_path)

                    if os.path.exists(full_path):
                        img = Image.open(full_path)
                        img.thumbnail((150, 150))
                        photo = ImageTk.PhotoImage(img)

                        img_label = tk.Label(box, image=photo)
                        img_label.image = photo
                        img_label.pack(anchor="w")

                tk.Label(
                            box,
                            text="Instructions:",
                            font=("Arial", 9, "bold")
                        ).pack(anchor="w", pady=(4,0))

                tk.Label(
                            box,
                            text=r.instructions,
                            wraplength=450,
                            justify="left"
                        ).pack(anchor="w")
                if r.creator == self.app.current_user.username:
                    btn_frame = tk.Frame(box)
                    btn_frame.pack(anchor="e", pady=3)

                    tk.Button(
                        btn_frame,
                        text="Edit",
                        width=8,
                        command=lambda rec=r: self.edit_recipe(rec, win)
                    ).pack(side="left", padx=2)

                    tk.Button(
                        btn_frame,
                        text="Delete",
                        width=8,
                        command=lambda rec=r: self.delete_recipe(rec, win)
                    ).pack(side="left", padx=2)



        search.bind("<KeyRelease>",lambda e:refresh())
        refresh()






    def delete_recipe(self, recipe, window):
        self.app.recipe_list.remove(recipe)
        self.app.save_recipes()
        window.destroy()
        self.view_recipes()

    def edit_recipe(self, recipe, window):
        edit = tk.Toplevel()
        edit.title("Edit Recipe")

        name = tk.Entry(edit)
        name.insert(0, recipe.name)
        name.pack()

        instructions = tk.Text(edit, height=5)
        instructions.insert("1.0", recipe.instructions)
        instructions.pack()

        servings = tk.Entry(edit)
        servings.insert(0, recipe.servings)
        servings.pack()

        time = tk.Entry(edit)
        time.insert(0, recipe.time)
        time.pack()

        def save():
            recipe.name = name.get()
            recipe.instructions = instructions.get("1.0", "end").strip()
            recipe.servings = int(servings.get())
            recipe.time = int(time.get())
            self.app.save_recipes()

            edit.destroy()
            window.destroy()
            self.view_recipes()

        tk.Button(edit, text="Save", command=save).pack()

        
    def add_base_ingredient(self):
        name = simpledialog.askstring("Ingredient", "Ingredient name")
        if not name:
            return

        name = name.lower()
        if name in self.app.base_ingredients:
            messagebox.showerror("Error", "Ingredient already exists")
            return

        unit = simpledialog.askstring("Unit", "Measurement unit (e.g. g, tsp, cup)")
        calories = float(simpledialog.askstring("Calories", "Calories per unit"))

        self.app.base_ingredients[name] = Ingredient(name, 1, calories, unit)
        self.app.save_ingredients()

        messagebox.showinfo("Success", "Ingredient added")

    # ---------- SCHEDULE ----------
    def schedule_page(self):
        win=tk.Toplevel()
        tk.Label(win,text="Select week start").pack()
        cal=DateEntry(win); cal.pack()
        week_label = tk.Label(win, font=("Arial",10,"italic"))
        week_label.pack(pady=3)
        grid=tk.Frame(win); grid.pack(fill="both",expand=True)
        weekly_cal_label = tk.Label(win, font=("Arial",12,"bold"))
        weekly_cal_label.pack(pady=5)
        def load_week():
            for w in grid.winfo_children(): w.destroy()
            selected = cal.get_date()

            # force week start to Saturday
            week_start = selected - timedelta(days=(selected.weekday() - 5) % 7)
            week = week_start.isoformat()
            week_label.config(text=f"Week: {week_start.strftime('%b %d, %Y')} → "f"{(week_start + timedelta(days=6)).strftime('%b %d, %Y')}")

            self.app.init_week(self.app.current_user.username,week)
            data=self.app.schedules[self.app.current_user.username][week]

            tk.Label(grid,text="").grid(row=0,column=0)
            for c,m in enumerate(MEALS,1):
                tk.Label(grid,text=m).grid(row=0,column=c)

            total=0
            for r,(d,meals) in enumerate(data.items(),1):
                day_cal=0
                tk.Label(grid,text=d).grid(row=r,column=0)
                for c,m in enumerate(MEALS,1):
                    cell=tk.Frame(grid,bd=1,relief="ridge")
                    cell.grid(row=r,column=c,sticky="nsew")
                    for rn in meals[m]:
                        tk.Label(cell,text=rn).pack(anchor="w")
                        rec=next(x for x in self.app.recipe_list if x.name==rn)
                        day_cal += rec.calories
                        total+=rec.calories
                    tk.Button(cell,text="+",
                              command=lambda dd=d,mm=m:self.add_meal(week,dd,mm,load_week)).pack()
                tk.Label(grid,text=f"{day_cal} cal", font=("Arial",9,"italic")).grid(row=r, column=len(MEALS)+1)

            weekly_cal_label.config(text=f"Weekly Calories: {total}")

        cal.bind("<<DateEntrySelected>>", lambda e: load_week())
        load_week()

    def add_meal(self, week, day, meal, refresh):
        win=tk.Toplevel()
        search=tk.Entry(win); search.pack(fill="x")
        lb=tk.Listbox(win); lb.pack(fill="both",expand=True)

        def update():
            lb.delete(0,"end")
            q=search.get().lower()
            for r in self.app.recipe_list:
                if q in r.name.lower():
                    lb.insert("end",r.name)

        def select():
            name=lb.get(lb.curselection())
            self.app.schedules[self.app.current_user.username][week][day][meal].append(name)
            self.app.save_schedules()
            win.destroy()
            refresh()

        search.bind("<KeyRelease>",lambda e:update())
        tk.Button(win,text="Add",command=select).pack()
        update()

    # ---------- SHOPPING ----------
    def shopping_page(self):
        win=tk.Toplevel()
        tk.Label(win,text="Select week").pack()
        cal=DateEntry(win); cal.pack()
        frame=tk.Frame(win); frame.pack(fill="both",expand=True)

        def load():
            for w in frame.winfo_children(): w.destroy()
            selected = cal.get_date()

            # force week start to Saturday
            week_start = selected - timedelta(days=(selected.weekday() - 5) % 7)
            week = week_start.isoformat()

            self.app.shopping.setdefault(self.app.current_user.username,{}).setdefault(week,{})
            items={}

            for d in self.app.schedules.get(self.app.current_user.username,{}).get(week,{}).values():
                for m in d.values():
                    for rname in m:
                        r=next(x for x in self.app.recipe_list if x.name==rname)
                        for i in r.ingredients:
                            items[i.name]=items.get(i.name,0)+i.quantity

            for ing,qty in items.items():
                var=tk.BooleanVar(value=self.app.shopping[self.app.current_user.username][week].get(ing,False))
                def toggle(i=ing,v=var):
                    self.app.shopping[self.app.current_user.username][week][i]=v.get()
                    self.app.save_shopping()
                tk.Checkbutton(frame,text=f"{ing}: {qty}",variable=var,
                               command=toggle).pack(anchor="w")

        cal.bind("<<DateEntrySelected>>",lambda e:load())
        load()




    def manage_users(self):
        win = tk.Toplevel()
        win.title("Manage Users")

        listbox = tk.Listbox(win)
        listbox.pack(fill="both", expand=True)

        # Load users
        users = []
        if os.path.exists("users.txt"):
            with open("users.txt") as f:
                for line in f:
                    username, password, role = line.strip().split(",")
                    users.append((username, password, role))
                    listbox.insert("end", f"{username} ({role})")

        def delete_user():
            selection = listbox.curselection()
            if not selection:
                return

            index = selection[0]
            username_to_delete = users[index][0]

            # prevent admin from deleting themselves
            if username_to_delete == self.app.current_user.username:
                messagebox.showerror("Error", "You cannot delete yourself.")
                return

            users.pop(index)
            listbox.delete(index)

            # rewrite file
            with open("users.txt", "w") as f:
                for u, p, r in users:
                    f.write(f"{u},{p},{r}\n")

        tk.Button(win, text="Delete Selected User", command=delete_user).pack(pady=5)

# ===================== RUN =====================

if __name__=="__main__":
    root=tk.Tk()
    root.geometry("500x300")
    RecipeGUI(root)
    root.mainloop()
