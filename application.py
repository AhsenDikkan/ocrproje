from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host=app.config["APP_CONFIG"]["app"]["host"], port=app.config["APP_CONFIG"]["app"]["port"], debug=app.config["APP_CONFIG"]["app"]["debug"])
