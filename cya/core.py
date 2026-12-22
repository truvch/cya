def undisclosed_files(expected_files, read_files, message):
    undisclosed = []
    for x in expected_files:
        if x not in read_files and x.lower() not in message.lower():
            undisclosed.append(x)

    return undisclosed