from collection import Counter


def distances(y, X):
    result = {}

    for x in X:
        d = abs(y - x)

        if d in result:
            result[d] += 1
        else:
            result[d] = 1

    return result


print(distances(5, [0, 2, 7, 10]))
