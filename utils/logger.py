logs = []

def log(message):
    print(message)
    logs.append(message)

def get_logs():
    return logs

def clear_logs():
    global logs
    logs = []