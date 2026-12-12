def binary_search(sorted_items, search_term, key=lambda item: item):
    # list needs to be sorted by key (lowercase) first otherwise this wont work
    term = search_term.lower()

    def matches(index):
        return term in key(sorted_items[index]).lower()

    low, high = 0, len(sorted_items) - 1
    while low <= high:
        mid = (low + high) // 2
        if matches(mid):
            # all the matches are next to eachother bc its sorted
            # so just expand left and right from mid
            start = mid
            while start > 0 and matches(start - 1):
                start -= 1
            end = mid
            while end < len(sorted_items) - 1 and matches(end + 1):
                end += 1
            return sorted_items[start:end + 1]
        if term < key(sorted_items[mid]).lower():
            high = mid - 1
        else:
            low = mid + 1
    return []


def merge_sort(items, key=lambda item: item, reverse=False):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        left_key, right_key = key(left[i]), key(right[j])
        # take left one if equal so order stays the same (stable)
        take_left = left_key >= right_key if reverse else left_key <= right_key
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
