"""Searching and sorting algorithms, written from scratch."""


def binary_search(sorted_items, search_term, key=lambda item: item):
    """Find items whose key contains search_term.

    sorted_items must already be sorted by key (case-insensitive).
    Binary search finds one match, then the neighbours on each side are
    checked, because matching items sit next to each other in a sorted list.
    This works best when the search term is the start of the name.
    """
    term = search_term.lower()

    def matches(index):
        return term in key(sorted_items[index]).lower()

    low, high = 0, len(sorted_items) - 1
    while low <= high:
        mid = (low + high) // 2
        if matches(mid):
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
    """Return a new sorted list. Runs in O(n log n) time.

    Split the list in half, sort each half, then merge the two sorted halves.
    """
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
    """Combine two sorted lists into one sorted list."""
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        left_key, right_key = key(left[i]), key(right[j])
        # On ties take from the left first, so equal items keep their order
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
