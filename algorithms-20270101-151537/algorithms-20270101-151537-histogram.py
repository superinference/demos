def largest_rectangle(heights):
    """Return (area, height, left, right), with inclusive zero-based bounds."""
    best = (0, 0, 0, -1)
    stack = []

    for right in range(len(heights) + 1):
        height = heights[right] if right < len(heights) else 0
        left = right
        while stack and stack[-1][1] > height:
            left, previous_height = stack.pop()
            area = previous_height * (right - left)
            if area > best[0]:
                best = (area, previous_height, left, right - 1)
        if not stack or stack[-1][1] < height:
            stack.append((left, height))

    return best


def main():
    heights = [2, 1, 5, 6, 2, 3]
    area, height, left, right = largest_rectangle(heights)

    for level in range(max(heights), 0, -1):
        row = []
        for i, building in enumerate(heights):
            if level <= height and left <= i <= right:
                row.append('*')
            elif level <= building:
                row.append('#')
            else:
                row.append(' ')
        print(' '.join(row).rstrip())
    print('-' * (2 * len(heights) - 1))
    print(' '.join(str(i) for i in range(1, len(heights) + 1)))
    print(f'Largest rectangle: area {area}, height {height}, buildings {left + 1}-{right + 1} (1-based).')


if __name__ == '__main__':
    main()
